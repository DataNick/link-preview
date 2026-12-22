import pytest
import fakeredis
import httpx
import respx
from fastapi.testclient import TestClient
from link_preview_api.main import app

client = TestClient(app)
# use a pretend, in-memory Redis
@pytest.fixture(autouse=True)
def fake_cache(monkeypatch):
    fake = fakeredis.FakeAsyncRedis()
    monkeypatch.setattr("link_preview_api.main.cache", fake) #temporarily replace this thing with that
    #link_preview_api.main.cache is what to replace. it is the cache variable in main.py
    return fake 
# def clear_cache():
#     DICT_CACHE.clear() removed DICT_CACHE in favour of Redis 


async def fake_ssrf_check(url):
    """Blocks localhost; everything else is treated as public."""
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
    monkeypatch.setattr("link_preview_api.main.ssrf_check", fake_ssrf_check)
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

@respx.mock
def test_preview_batch_returns_preview_and_error(monkeypatch):
    monkeypatch.setattr("link_preview_api.main.ssrf_check", fake_ssrf_check)
    respx.get("https://example.com").mock(
        return_value = httpx.Response(200, text='<meta property="og:title" content="GitHub">')
    )
    respx.get("https://www.example.com").mock(
        return_value = httpx.Response(200, text='<meta property="og:title" content="GitHub">')
    )
    r = client.post("/preview/batch", json=({"urls": ["https://example.com", "http://127.0.0.1:8000", "https://www.example.com"]}))
    results = r.json()["previews"]
    assert r.status_code == 200
    assert [x["url"] for x in results] == ["https://example.com", "http://127.0.0.1:8000", "https://www.example.com"]
    assert results[0]["response"]["title"] == "GitHub"
    assert results[1]["error"] == "URL points to a private or internal address"
    assert results[2]["response"] is not None

    def test_preview_batch_rejects_non_list():
      r = client.post("/preview/batch", json={"urls": "https://www.example.com"})
      assert r.status_code == 422