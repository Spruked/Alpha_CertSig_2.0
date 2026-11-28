"""Native Alpha CertSig web origin. No authoritative issuance routes."""
import hmac
import os
from pathlib import Path
from threading import Lock

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field

from .demo import engine_available, render_operator_demo

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "frontend" / "dist"
app = FastAPI(title="Alpha CertSig Elite", docs_url=None, redoc_url=None, openapi_url=None)
demo_lock = Lock()


class DemoRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    owner: str = Field(min_length=1, max_length=40, pattern=r"^[^\x00-\x1f\x7f]+$")


def demo_secret():
    token = os.environ.get("ALPHA_DEMO_TOKEN", "")
    return token if len(token) >= 32 and token.isascii() else ""


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/status")
def status():
    available = engine_available()
    return JSONResponse({"engine_installed": available,
                         "operator_demo_enabled": bool(demo_secret() and available),
                         "authoritative_issuance": False, "nft_minting": False,
                         "checkout": False, "registry": False},
                        headers={"Cache-Control": "no-store"})


@app.post("/api/demo/operator")
def operator_demo(request: DemoRequest, authorization: str = Header(default="")):
    secret = demo_secret()
    if not secret:
        raise HTTPException(503, "Operator demonstration is disabled.")
    if not hmac.compare_digest(authorization.encode("utf-8"), ("Bearer " + secret).encode("utf-8")):
        raise HTTPException(401, "Operator access required.")
    if not engine_available():
        raise HTTPException(503, "Pinned engine is not installed.")
    if not demo_lock.acquire(blocking=False):
        raise HTTPException(429, "A demonstration is already running.")
    try:
        archive = render_operator_demo(request.owner)
    except Exception:
        raise HTTPException(503, "Engine demonstration failed.") from None
    finally:
        demo_lock.release()
    return Response(archive, media_type="application/zip",
                    headers={"Content-Disposition": 'attachment; filename="alpha-operator-demonstration.zip"',
                             "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})


@app.get("/demo-record/{identifier}")
def demo_record(identifier: str):
    return JSONResponse({"status": "not_issued", "detail": "Demonstration only; no authoritative record is registered."}, status_code=410)


@app.get("/{path:path}", include_in_schema=False)
def frontend(path: str):
    if path == "api" or path.startswith("api/"):
        raise HTTPException(404)
    if path in ("", "studio", "studio/"):
        candidate = DIST / "index.html"
    else:
        candidate = (DIST / path).resolve()
        if not candidate.is_relative_to(DIST.resolve()):
            raise HTTPException(404)
    if not candidate.is_file():
        raise HTTPException(503 if path in ("", "studio", "studio/") else 404,
                            "Frontend not built." if path in ("", "studio", "studio/") else "Not found.")
    return FileResponse(candidate)
