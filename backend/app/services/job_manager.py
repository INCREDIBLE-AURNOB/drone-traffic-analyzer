import threading
from typing import Dict, Optional, Any
from datetime import datetime


class JobManager:
    """Thread-safe in-memory job store."""

    def __init__(self):
        self._jobs: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()

    def create_job(self, job_id: str, filename: str, input_path: str) -> Dict:
        with self._lock:
            job = {
                "job_id": job_id,
                "filename": filename,
                "input_path": input_path,
                "status": "queued",          # queued | processing | completed | failed
                "progress": 0,               # 0-100
                "stage": "Waiting to start",
                "created_at": datetime.utcnow().isoformat(),
                "completed_at": None,
                "processing_duration_seconds": None,
                "total_frames": None,
                "frames_processed": None,
                "output_video_path": None,
                "report_path": None,
                "summary": None,             # populated on completion
                "error": None,
            }
            self._jobs[job_id] = job
            return job

    def get_job(self, job_id: str) -> Optional[Dict]:
        with self._lock:
            return dict(self._jobs[job_id]) if job_id in self._jobs else None

    def update_job(self, job_id: str, **kwargs):
        with self._lock:
            if job_id in self._jobs:
                self._jobs[job_id].update(kwargs)

    def list_jobs(self):
        with self._lock:
            return [dict(j) for j in self._jobs.values()]


# Singleton instance shared across the app
job_manager = JobManager()
