from fastapi.testclient import TestClient
from link_preview_api.main import app

client = TestClient(app)

def test_preview_rejects_internal_url():
    response = client.get("/preview", params={"url": "http://127.0.0.1:8000"})
    assert response.status_code == 400

def test_preview_success_good_url():
    response = client.get("/preview", params={"url": "https://github.com"})
    assert response.status_code == 200    