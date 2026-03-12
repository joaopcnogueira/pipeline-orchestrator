"""
worker.py
---------
Worker que executa o pipeline. Roda na máquina onde o pipeline é executado.
Uso: uv run uvicorn worker:app --host 0.0.0.0 --port 8001
"""

from datetime import datetime
from fastapi import FastAPI
from fastapi.responses import JSONResponse

import pipeline

app = FastAPI(title="Pipeline Worker", version="1.0.0")


@app.post("/execute", summary="Executa o pipeline")
def execute():
    try:
        result = pipeline.run()
        return {"result": result}
    except Exception as exc:
        return JSONResponse(status_code=500, content={"error": str(exc)})


@app.get("/health", summary="Health check do worker")
def health():
    return {"status": "ok", "timestamp": datetime.now().isoformat()}
