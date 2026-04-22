import uuid
import os
import asyncio
from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, StreamingResponse
from typing import Optional
import json

from app.services.job_manager import job_manager
from app.services.pipeline import run_pipeline

router = APIRouter()


@router.post("/upload")
async def upload_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    """Upload a video file and start processing."""
    if not file.filename.lower().endswith((".mp4", ".avi", ".mov", ".mkv")):
        raise HTTPException(status_code=400, detail="Only video files are accepted (.mp4, .avi, .mov, .mkv)")

    job_id = str(uuid.uuid4())
    upload_path = f"uploads/{job_id}_{file.filename}"

    # Save the uploaded file
    contents = await file.read()
    with open(upload_path, "wb") as f:
        f.write(contents)

    # Register the job
    job_manager.create_job(job_id, file.filename, upload_path)

    # Start background processing
    background_tasks.add_task(run_pipeline, job_id, upload_path)

    return {"job_id": job_id, "filename": file.filename, "status": "queued"}


@router.get("/job/{job_id}/status")
async def get_job_status(job_id: str):
    """Get the current status and progress of a processing job."""
    job = job_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.get("/job/{job_id}/stream")
async def stream_job_progress(job_id: str):
    """SSE endpoint for real-time progress updates."""
    job = job_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    async def event_generator():
        last_progress = -1
        while True:
            job = job_manager.get_job(job_id)
            if not job:
                break

            current_progress = job.get("progress", 0)
            if current_progress != last_progress:
                last_progress = current_progress
                data = json.dumps(job)
                yield f"data: {data}\n\n"

            if job["status"] in ("completed", "failed"):
                break

            await asyncio.sleep(0.5)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/job/{job_id}/report")
async def download_report(job_id: str):
    """Download the generated CSV/Excel report."""
    job = job_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job["status"] != "completed":
        raise HTTPException(status_code=400, detail="Processing not yet complete")

    report_path = job.get("report_path")
    if not report_path or not os.path.exists(report_path):
        raise HTTPException(status_code=404, detail="Report file not found")

    return FileResponse(
        path=report_path,
        filename=f"traffic_report_{job_id}.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@router.get("/job/{job_id}/video")
async def get_processed_video(job_id: str):
    """Stream the processed output video."""
    job = job_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job["status"] != "completed":
        raise HTTPException(status_code=400, detail="Processing not yet complete")

    video_path = job.get("output_video_path")
    if not video_path or not os.path.exists(video_path):
        raise HTTPException(status_code=404, detail="Processed video not found")

    return FileResponse(
        path=video_path,
        media_type="video/mp4",
        filename=f"analyzed_{job_id}.mp4",
    )


@router.get("/jobs")
async def list_jobs():
    """List all processing jobs."""
    return {"jobs": job_manager.list_jobs()}
