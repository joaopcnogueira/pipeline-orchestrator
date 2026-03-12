"""
app/main.py
-----------
API de orquestração do pipeline.
Dispara o pipeline remotamente via worker HTTP.
"""

import os
import threading
from datetime import datetime

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

from app.jobs import JobStatus, create_job, get_job, list_jobs, update_job

load_dotenv()
WORKER_URL = os.environ.get("WORKER_URL", "http://localhost:8001")

app = FastAPI(
    title="Pipeline Orchestrator API",
    description="Orquestrador de pipelines via HTTP.",
    version="1.0.0",
)


# ── Execução assíncrona ──────────────────────────────────────────────────────

def _run_pipeline(job_id: str):
    """Chama o worker remotamente e atualiza o job."""
    update_job(job_id, status=JobStatus.RUNNING, started_at=datetime.now().isoformat())
    try:
        resp = httpx.post(f"{WORKER_URL}/execute", timeout=300)
        data = resp.json()
        if resp.status_code == 200:
            update_job(
                job_id,
                status=JobStatus.COMPLETED,
                finished_at=datetime.now().isoformat(),
                result=data.get("result"),
            )
        else:
            update_job(
                job_id,
                status=JobStatus.FAILED,
                finished_at=datetime.now().isoformat(),
                error=data.get("error", f"Worker retornou status {resp.status_code}"),
            )
    except Exception as exc:
        update_job(
            job_id,
            status=JobStatus.FAILED,
            finished_at=datetime.now().isoformat(),
            error=str(exc),
        )


# ── Endpoints ────────────────────────────────────────────────────────────────

@app.post("/pipelines/run", summary="Dispara o pipeline")
def trigger_pipeline():
    """
    Cria um job e dispara o pipeline no worker remoto.
    Retorna imediatamente com o job_id para acompanhamento.
    """
    job_id = create_job()
    thread = threading.Thread(target=_run_pipeline, args=(job_id,), daemon=True)
    thread.start()
    return {"job_id": job_id, "status": "pending"}


@app.get("/jobs/{job_id}", summary="Consulta um job")
def get_job_status(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job não encontrado")
    return job


@app.get("/jobs", summary="Lista todos os jobs")
def list_all_jobs():
    return list_jobs()


@app.get("/health", summary="Health check")
def health():
    checks = {"timestamp": datetime.now().isoformat()}

    # Verifica o banco de dados
    try:
        from app.jobs import _get_conn
        with _get_conn() as conn:
            conn.execute("SELECT 1")
        checks["database"] = "ok"
    except Exception as exc:
        checks["database"] = f"error: {exc}"

    # Verifica o worker
    try:
        resp = httpx.get(f"{WORKER_URL}/health", timeout=5)
        checks["worker"] = "ok" if resp.status_code == 200 else f"status {resp.status_code}"
    except Exception:
        checks["worker"] = "unreachable"

    all_ok = checks["database"] == "ok" and checks["worker"] == "ok"
    checks["status"] = "ok" if all_ok else "unhealthy"

    if not all_ok:
        return JSONResponse(status_code=503, content=checks)
    return checks
