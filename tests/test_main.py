import pytest
import httpx
import respx
from fastapi.testclient import TestClient
from link_preview_api.main import DICT_CACHE, app

client = TestClient(app)

@pytest.fixture(autouse=True)
def clear_cache():
    DICT_CACHE.clear()

async def fake_ssrf_check(url):
    return False

async def fake_second_ssrf_check_test_internal(url):
    return "127.0.0.1" in url

# def test_preview_rejects_internal_url():
#     response = client.get("/preview", params={"url": "http://127.0.0.1:8000"})
#     assert response.status_code == 400

# def test_preview_blocks_internal_url():
#     r = client.get("/preview", params={"url": "http://localhost"})
#     assert r.status_code == 400

# this merges the two tests above into one parameterized test
@pytest.mark.parametrize("url", ["http://127.0.0.1:8000", "http://localhost"])
def test_preview_blocks_internal_url(url):
    r = client.get("/preview", params={"url": url})
    assert r.status_code == 400

@respx.mock
def test_preview_success_good_url(monkeypatch):
    monkeypatch.setattr("link_preview_api.main.ssrf_check", fake_ssrf_check)
    respx.get("https://github.com").mock(
        return_value=httpx.Response(200, text='<meta property="og:title" content="GitHub">')
    )
    response = client.get("/preview", params={"url": "https://github.com"})
    assert response.status_code == 200
    assert response.json()["title"] == "GitHub"

@respx.mock
def test_preview_unreachable_site(monkeypatch):
    monkeypatch.setattr("link_preview_api.main.ssrf_check", fake_ssrf_check)
    respx.get("https://example.com").mock(side_effect=httpx.ConnectError("down"))
    r = client.get("/preview", params={"url": "https://example.com"})
    assert r.status_code == 502

@respx.mock
def test_preview_site_error(monkeypatch):
    monkeypatch.setattr("link_preview_api.main.ssrf_check", fake_ssrf_check)
    respx.get("https://example.com").mock(
        return_value=httpx.Response(404, text="Not Found")
    )
    r = client.get("/preview", params={"url": "https://example.com"})
    assert r.status_code == 502

@respx.mock
def test_preview_blocks_redirect_to_internal(monkeypatch):
    monkeypatch.setattr("link_preview_api.main.ssrf_check", fake_second_ssrf_check_test_internal)
    respx.get("https://example.com").mock(
        return_value=httpx.Response(302, headers={"Location": "http://127.0.0.1:8000"})
    )
    r = client.get("/preview", params={"url": "https://example.com"})
    assert r.status_code == 400

@respx.mock
def test_preview_uses_cache_on_second_call(monkeypatch):
    monkeypatch.setattr("link_preview_api.main.ssrf_check", fake_ssrf_check)
    route = respx.get("https://example.com").mock(
        return_value = httpx.Response(200, text='<meta property="og:title" content="GitHub">')
    )

    first = client.get("/preview", params={"url": "https://example.com"})
    second = client.get("/preview", params={"url": "https://example.com"})

    assert first.status_code == 200
    assert second.json() == first.json()   # same preview both times
    assert route.call_count == 1  # Ensure the route was called only once, meaning the second call used the cache