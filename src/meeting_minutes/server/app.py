from __future__ import annotations

import queue
import threading
import uuid
from pathlib import Path

from fastapi import Body, Depends, FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from meeting_minutes import config, pipeline, store

WEB_DIR = Path(__file__).resolve().parent.parent / "web"

app = FastAPI(title="会议纪要")
_job_queue: queue.Queue[str] = queue.Queue()


def _worker() -> None:
    while True:
        job_id = _job_queue.get()
        try:
            pipeline.run(job_id)
        finally:
            _job_queue.task_done()


@app.on_event("startup")
def _startup() -> None:
    store.init_db()
    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    threading.Thread(target=_worker, daemon=True).start()


def _access_code() -> str:
    return (config.load_secrets().get("access") or {}).get("code", "")


def require_access(request: Request) -> None:
    code = _access_code()
    if code and request.cookies.get("mm_access") != code:
        raise HTTPException(status_code=401, detail="需要访问口令")


@app.post("/api/login")
def login(response: Response, payload: dict = Body(...)) -> dict:
    code = _access_code()
    if code and payload.get("code") != code:
        raise HTTPException(status_code=401, detail="口令错误")
    response.set_cookie("mm_access", code or "open", httponly=True, samesite="lax", max_age=2592000)
    return {"ok": True}


@app.post("/api/jobs", dependencies=[Depends(require_access)])
def create_job(file: UploadFile = File(...)) -> dict:
    job_id = uuid.uuid4().hex
    suffix = Path(file.filename or "audio").suffix or ".bin"
    dest = config.UPLOAD_DIR / f"{job_id}{suffix}"
    with open(dest, "wb") as out:
        while chunk := file.file.read(1 << 20):
            out.write(chunk)
    store.create_job(file.filename or "audio", str(dest), job_id)
    _job_queue.put(job_id)
    return {"id": job_id}


@app.get("/api/jobs", dependencies=[Depends(require_access)])
def list_jobs() -> list[dict]:
    return store.list_jobs()


@app.get("/api/jobs/{job_id}", dependencies=[Depends(require_access)])
def get_job(job_id: str) -> dict:
    job = store.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    return job


@app.get("/manifest.webmanifest")
def manifest() -> FileResponse:
    return FileResponse(WEB_DIR / "manifest.webmanifest", media_type="application/manifest+json")


@app.get("/sw.js")
def service_worker() -> FileResponse:
    return FileResponse(WEB_DIR / "sw.js", media_type="application/javascript")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")


app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")
