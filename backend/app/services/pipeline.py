"""
Main processing pipeline.

Flow:
  1. Open video with OpenCV
  2. For each frame (with optional frame skipping):
       a. Run YOLOv8 detection filtered to vehicle classes
       b. Update the IoU tracker
       c. Draw bounding boxes + track IDs onto the frame
  3. Write annotated frames to output MP4
  4. Generate Excel report
  5. Update job status throughout
"""

from __future__ import annotations
import os
import time
import traceback
from pathlib import Path

import cv2
import numpy as np

from app.services.job_manager import job_manager
from app.services.tracker import VehicleTracker
from app.services.reporter import generate_report

# YOLO vehicle class IDs (COCO dataset)
VEHICLE_CLASS_IDS = {
    2: "car",
    3: "motorcycle",
    5: "bus",
    7: "truck",
}

# Frame skip: process every Nth frame (1 = every frame)
FRAME_SKIP = 2

# Detection confidence threshold
CONF_THRESHOLD = 0.35

# Resize for faster inference (None to disable)
INFERENCE_WIDTH = 640


def run_pipeline(job_id: str, input_path: str):
    """Entry point called by BackgroundTasks."""
    try:
        _process(job_id, input_path)
    except Exception as e:
        job_manager.update_job(
            job_id,
            status="failed",
            error=str(e),
            stage="Pipeline error",
        )
        traceback.print_exc()


def _process(job_id: str, input_path: str):
    # ── Load model (lazy import so startup is fast) ───────────────────────────
    job_manager.update_job(job_id, status="processing", stage="Loading AI model", progress=2)

    import torch  # noqa: PLC0415
    from ultralytics import YOLO  # noqa: PLC0415

    # Dynamic device selection:
    # 1. NVIDIA GPU (CUDA)  — Windows/Linux with NVIDIA card
    # 2. Apple Silicon (MPS) — Mac M1/M2/M3
    # 3. CPU                 — fallback for everyone else
    if torch.cuda.is_available():
        device = "cuda"
    elif torch.backends.mps.is_available():
        device = "mps"
    else:
        device = "cpu"

    print(f"[ANTS] Using device: {device.upper()}")
    job_manager.update_job(job_id, stage=f"Loading AI model ({device.upper()})", progress=2)

    model = YOLO("yolov8n.pt")
    model.to(device)

    # ── Open video ────────────────────────────────────────────────────────────
    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {input_path}")

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    orig_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    orig_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    job_manager.update_job(
        job_id,
        total_frames=total_frames,
        stage="Starting detection",
        progress=5,
    )

    # ── Output video writer ───────────────────────────────────────────────────
    os.makedirs("outputs", exist_ok=True)
    out_path = f"outputs/{job_id}_analyzed.mp4"
    # avc1 (H.264) works on Linux/Windows; mp4v is the safe fallback for Mac
    import platform  # noqa: PLC0415
    codec = "avc1" if platform.system() != "Darwin" else "mp4v"
    fourcc = cv2.VideoWriter_fourcc(*codec)
    writer = cv2.VideoWriter(out_path, fourcc, fps / FRAME_SKIP, (orig_w, orig_h))

    tracker = VehicleTracker()
    start_time = time.time()
    frame_idx = 0
    frames_written = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame_idx += 1
        timestamp = frame_idx / fps

        # Frame skipping
        if frame_idx % FRAME_SKIP != 0:
            continue

        # ── Run YOLO ─────────────────────────────────────────────────────────
        results = model(
            frame,
            imgsz=INFERENCE_WIDTH,
            conf=CONF_THRESHOLD,
            classes=list(VEHICLE_CLASS_IDS.keys()),
            verbose=False,
            device=device,
        )[0]

        detections = []
        for box in results.boxes:
            cls_id = int(box.cls[0])
            if cls_id not in VEHICLE_CLASS_IDS:
                continue
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            detections.append({
                "box": [x1, y1, x2, y2],
                "cls": cls_id,
                "cls_name": VEHICLE_CLASS_IDS[cls_id],
                "confidence": float(box.conf[0]),
            })

        # ── Update tracker ────────────────────────────────────────────────────
        active_tracks = tracker.update(detections, frame_idx, timestamp)

        # ── Annotate frame ────────────────────────────────────────────────────
        annotated = _draw_annotations(frame, active_tracks, tracker.unique_count)

        writer.write(annotated)
        frames_written += 1

        # ── Update progress ───────────────────────────────────────────────────
        progress = min(95, 5 + int(90 * frame_idx / max(total_frames, 1)))
        job_manager.update_job(
            job_id,
            progress=progress,
            frames_processed=frame_idx,
            stage=f"Processing frame {frame_idx}/{total_frames}",
        )

    cap.release()
    writer.release()

    processing_duration = round(time.time() - start_time, 2)

    # ── Generate report ───────────────────────────────────────────────────────
    job_manager.update_job(job_id, stage="Generating report", progress=97)
    report_path = generate_report(
        job_id=job_id,
        detection_log=tracker.detection_log,
        type_counts=tracker.type_counts,
        unique_count=tracker.unique_count,
        total_frames=total_frames,
        fps=fps,
        processing_duration=processing_duration,
    )

    # ── Finalize ──────────────────────────────────────────────────────────────
    job_manager.update_job(
        job_id,
        status="completed",
        progress=100,
        stage="Done",
        completed_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        processing_duration_seconds=processing_duration,
        output_video_path=out_path,
        report_path=report_path,
        summary={
            "unique_vehicles": tracker.unique_count,
            "vehicle_breakdown": tracker.type_counts,
            "total_frames": total_frames,
            "frames_processed": frames_written,
            "fps": fps,
            "processing_duration_seconds": processing_duration,
        },
    )


# ── Annotation helpers ────────────────────────────────────────────────────────

COLORS = {
    "car":        (52,  211, 153),   # emerald
    "truck":      (251, 146, 60),    # orange
    "bus":        (129, 140, 248),   # indigo
    "motorcycle": (250, 204, 21),    # yellow
}
DEFAULT_COLOR = (148, 163, 184)      # slate


def _draw_annotations(frame: np.ndarray, tracks: list, total_count: int) -> np.ndarray:
    out = frame.copy()

    for trk in tracks:
        x1, y1, x2, y2 = [int(v) for v in trk["box"]]
        color = COLORS.get(trk["cls_name"], DEFAULT_COLOR)
        label = f"#{trk['track_id']} {trk['cls_name']} {trk['confidence']:.0%}"

        # Box
        cv2.rectangle(out, (x1, y1), (x2, y2), color, 2)

        # Label background
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 1)
        cv2.rectangle(out, (x1, y1 - th - 8), (x1 + tw + 4, y1), color, -1)
        cv2.putText(out, label, (x1 + 2, y1 - 4),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 1, cv2.LINE_AA)

    # Count overlay (top-left HUD)
    hud = f"Unique Vehicles: {total_count}"
    cv2.rectangle(out, (10, 10), (260, 44), (0, 0, 0), -1)
    cv2.putText(out, hud, (16, 34),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2, cv2.LINE_AA)

    return out
