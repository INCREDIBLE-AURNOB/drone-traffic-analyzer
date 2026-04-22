"""
Simple IoU-based multi-object tracker inspired by ByteTrack.

Key design decisions:
- Each detection is matched to an existing track via IoU overlap.
- A track must be confirmed (seen for MIN_HITS frames) before it counts.
- A track is kept alive for MAX_AGE frames without a match (handles occlusion).
- A vehicle is counted ONCE when its track is first confirmed.
- Re-entering vehicles create new tracks but are deduplicated via a spatial
  "exit zone" check: if a new confirmed track's centroid is very close to a
  recently exited track's last centroid, it is merged rather than double-counted.
"""

from __future__ import annotations
import numpy as np
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Tuple
import time


# ── tuneable constants ────────────────────────────────────────────────────────
IOU_THRESHOLD = 0.3          # minimum IoU to associate detection with track
MIN_HITS = 3                 # frames a track must survive before being "confirmed"
MAX_AGE = 30                 # frames without a match before a track is deleted
REENTRY_DIST_THRESHOLD = 80  # pixel distance for re-entry dedup (centroid-based)
REENTRY_TIME_WINDOW = 5.0    # seconds: only suppress reentry within this window
# ─────────────────────────────────────────────────────────────────────────────

_next_id = 0

def _new_id() -> int:
    global _next_id
    _next_id += 1
    return _next_id


def _iou(boxA: np.ndarray, boxB: np.ndarray) -> float:
    """Compute IoU between two [x1,y1,x2,y2] boxes."""
    xA = max(boxA[0], boxB[0])
    yA = max(boxA[1], boxB[1])
    xB = min(boxA[2], boxB[2])
    yB = min(boxA[3], boxB[3])
    inter = max(0, xB - xA) * max(0, yB - yA)
    if inter == 0:
        return 0.0
    areaA = (boxA[2] - boxA[0]) * (boxA[3] - boxA[1])
    areaB = (boxB[2] - boxB[0]) * (boxB[3] - boxB[1])
    return inter / float(areaA + areaB - inter)


def _centroid(box: np.ndarray) -> np.ndarray:
    return np.array([(box[0] + box[2]) / 2, (box[1] + box[3]) / 2])


@dataclass
class Track:
    track_id: int
    box: np.ndarray          # [x1,y1,x2,y2]
    cls: int
    cls_name: str
    confidence: float
    hits: int = 1
    age: int = 0             # frames since last match
    confirmed: bool = False
    first_frame: int = 0
    first_timestamp: float = 0.0
    last_box: np.ndarray = field(default_factory=lambda: np.zeros(4))

    @property
    def centroid(self) -> np.ndarray:
        return _centroid(self.box)


@dataclass
class ExitedTrack:
    track_id: int
    centroid: np.ndarray
    cls: int
    cls_name: str
    exited_at: float  # wall-clock time


class VehicleTracker:
    """IoU-based tracker with double-counting prevention."""

    def __init__(self):
        self.tracks: List[Track] = []
        self.exited: List[ExitedTrack] = []   # recently closed confirmed tracks
        self.counted_ids: set = set()         # track_ids that have been counted

        # Aggregated stats
        self.unique_count: int = 0
        self.type_counts: Dict[str, int] = {}
        self.detection_log: List[Dict] = []   # per-detection records for report

    # ── public API ────────────────────────────────────────────────────────────

    def update(
        self,
        detections: List[Dict],   # each: {box, cls, cls_name, confidence}
        frame_idx: int,
        timestamp: float,
    ) -> List[Dict]:
        """
        Update tracker with new detections.
        Returns list of active confirmed tracks as dicts for annotation.
        """
        det_boxes = [np.array(d["box"]) for d in detections]

        # ── 1. Match detections to existing tracks via IoU ────────────────
        matched, unmatched_dets, unmatched_tracks = self._match(det_boxes)

        # ── 2. Update matched tracks ──────────────────────────────────────
        for t_idx, d_idx in matched:
            trk = self.tracks[t_idx]
            trk.last_box = trk.box.copy()
            trk.box = det_boxes[d_idx]
            trk.cls = detections[d_idx]["cls"]
            trk.cls_name = detections[d_idx]["cls_name"]
            trk.confidence = detections[d_idx]["confidence"]
            trk.hits += 1
            trk.age = 0
            if not trk.confirmed and trk.hits >= MIN_HITS:
                trk.confirmed = True

        # ── 3. Create new tracks for unmatched detections ─────────────────
        for d_idx in unmatched_dets:
            det = detections[d_idx]
            new_trk = Track(
                track_id=_new_id(),
                box=det_boxes[d_idx],
                cls=det["cls"],
                cls_name=det["cls_name"],
                confidence=det["confidence"],
                first_frame=frame_idx,
                first_timestamp=timestamp,
            )
            new_trk.last_box = new_trk.box.copy()
            self.tracks.append(new_trk)

        # ── 4. Age unmatched tracks; remove dead ones ─────────────────────
        surviving = []
        for i, trk in enumerate(self.tracks):
            if i in unmatched_tracks:
                trk.age += 1
            if trk.age > MAX_AGE:
                if trk.confirmed:
                    self.exited.append(ExitedTrack(
                        track_id=trk.track_id,
                        centroid=trk.centroid.copy(),
                        cls=trk.cls,
                        cls_name=trk.cls_name,
                        exited_at=time.time(),
                    ))
            else:
                surviving.append(trk)
        self.tracks = surviving

        # ── 5. Count newly confirmed tracks (with reentry dedup) ──────────
        for trk in self.tracks:
            if trk.confirmed and trk.track_id not in self.counted_ids:
                if not self._is_reentry(trk):
                    self.counted_ids.add(trk.track_id)
                    self.unique_count += 1
                    self.type_counts[trk.cls_name] = (
                        self.type_counts.get(trk.cls_name, 0) + 1
                    )
                    self.detection_log.append({
                        "track_id": trk.track_id,
                        "vehicle_type": trk.cls_name,
                        "first_frame": trk.first_frame,
                        "first_timestamp_sec": round(trk.first_timestamp, 3),
                        "confidence": round(trk.confidence, 3),
                    })
                else:
                    # Mark as counted so we don't revisit, but don't increment
                    self.counted_ids.add(trk.track_id)

        # ── 6. Return visible confirmed tracks for rendering ──────────────
        visible = []
        for trk in self.tracks:
            if trk.confirmed:
                visible.append({
                    "track_id": trk.track_id,
                    "box": trk.box.tolist(),
                    "cls_name": trk.cls_name,
                    "confidence": trk.confidence,
                })
        return visible

    # ── internals ─────────────────────────────────────────────────────────────

    def _match(
        self, det_boxes: List[np.ndarray]
    ) -> Tuple[List[Tuple[int, int]], List[int], List[int]]:
        """Greedy IoU matching."""
        if not self.tracks or not det_boxes:
            return [], list(range(len(det_boxes))), list(range(len(self.tracks)))

        iou_matrix = np.zeros((len(self.tracks), len(det_boxes)))
        for t, trk in enumerate(self.tracks):
            for d, dbox in enumerate(det_boxes):
                iou_matrix[t, d] = _iou(trk.box, dbox)

        matched, unmatched_dets, unmatched_tracks = [], [], []
        used_dets, used_trks = set(), set()

        # Greedy: highest IoU first
        indices = np.dstack(np.unravel_index(
            np.argsort(iou_matrix.ravel())[::-1], iou_matrix.shape
        ))[0]

        for t, d in indices:
            if iou_matrix[t, d] < IOU_THRESHOLD:
                break
            if t in used_trks or d in used_dets:
                continue
            matched.append((t, d))
            used_trks.add(t)
            used_dets.add(d)

        unmatched_dets = [d for d in range(len(det_boxes)) if d not in used_dets]
        unmatched_tracks = [t for t in range(len(self.tracks)) if t not in used_trks]
        return matched, unmatched_dets, unmatched_tracks

    def _is_reentry(self, trk: Track) -> bool:
        """
        Check if a newly confirmed track is likely a re-entry of a recently
        exited track (same class, close centroid, within time window).
        """
        now = time.time()
        for ex in self.exited:
            if ex.cls != trk.cls:
                continue
            if now - ex.exited_at > REENTRY_TIME_WINDOW:
                continue
            dist = float(np.linalg.norm(trk.centroid - ex.centroid))
            if dist < REENTRY_DIST_THRESHOLD:
                return True
        return False
