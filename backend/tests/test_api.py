from fastapi.testclient import TestClient
from backend.app import main

client = TestClient(main.app)
SECRET = "x" * 32


def test_health():
    assert client.get("/api/health").json() == {"status": "ok"}


def test_release_gates(monkeypatch):
    monkeypatch.delenv("ALPHA_DEMO_TOKEN", raising=False)
    assert client.get("/api/status").json()["authoritative_issuance"] is False
    assert client.get("/api/status").json()["nft_minting"] is False
    assert client.post("/api/demo/operator", json={"owner":"Demo"}).status_code == 503


def test_demo_requires_token(monkeypatch):
    monkeypatch.setenv("ALPHA_DEMO_TOKEN", SECRET)
    assert client.post("/api/demo/operator", json={"owner":"Demo"}).status_code == 401


def test_demo_rejects_extra_fields(monkeypatch):
    monkeypatch.setenv("ALPHA_DEMO_TOKEN", SECRET)
    assert client.post("/api/demo/operator", headers={"Authorization":"Bearer "+SECRET},
                       json={"owner":"Demo","authoritative":True}).status_code == 422


def test_demo_download_contract(monkeypatch):
    monkeypatch.setenv("ALPHA_DEMO_TOKEN", SECRET)
    monkeypatch.setattr(main, "engine_available", lambda: True)
    monkeypatch.setattr(main, "render_operator_demo", lambda owner: b"test archive")
    response = client.post("/api/demo/operator", headers={"Authorization":"Bearer "+SECRET}, json={"owner":"Demo"})
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["content-type"] == "application/zip"


def test_demo_not_registered():
    assert client.get("/demo-record/DEMO-ACS-1").status_code == 410


def test_unknown_api_not_frontend():
    assert client.get("/api/unknown").status_code == 404
