from fastapi.testclient import TestClient
from backend.app import main
from backend import accounts

def test_unified_public_pages(tmp_path,monkeypatch):
    monkeypatch.setattr(accounts,"DIST",tmp_path)
    for path in ("index.html","operators.html","studio.html","404.html"):
        (tmp_path/path).write_text("<h1>"+path+"</h1>")
    client=TestClient(main.app,follow_redirects=False)
    assert client.get("/").status_code==200
    assert "operators.html" in client.get("/operators").text
    assert client.get("/operators/").status_code==301
    assert "studio.html" in client.get("/studio").text
    assert client.get("/missing").status_code==404
    assert client.get("/api/health").json()=={"status":"ok"}
    assert client.get("/api/account/status").status_code==200
    assert client.get("/api/unknown").status_code==404
    assert client.get("/demo-record/test").status_code==410

def test_account_gate():
    client=TestClient(main.app,follow_redirects=False)
    assert client.get("/account/register").status_code==503
    assert client.get("/account/dashboard").status_code==503
