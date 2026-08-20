from __future__ import annotations

import logging
import os

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routers import analysis, audit, exports, facts, files, finance_tools, governance, health, questions
from app.db.session import init_db

app = FastAPI(title="Governed Financial Analysis Agent", version="0.1.0")

allowed_origins = os.environ.get("CORS_ALLOWED_ORIGINS", "http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    init_db()


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logging.getLogger("app.api").exception("unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"error_code": "internal_error", "message": "an internal error occurred; no details are exposed to the client"},
    )


app.include_router(health.router)
app.include_router(governance.router)
app.include_router(files.router)
app.include_router(facts.router)
app.include_router(analysis.router)
app.include_router(finance_tools.router)
app.include_router(questions.router)
app.include_router(exports.router)
app.include_router(audit.router)
