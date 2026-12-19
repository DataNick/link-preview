import socket
import pytest
from link_preview_api.url_check import ssrf_check

@pytest.mark.parametrize("url", [
    "http://localhost",
    "http://127.0.0.1:8000",
    "http://10.0.0.5",
    "http://192.168.1.1",
    "http://169.254.169.254/latest/meta-data",
    "http://[::1]",
    "http://0.0.0.0",
    "not a url",
    "ftp://example.com",       # new: non-web scheme
    "file:///etc/passwd",      # new: local file, no hostname
])
async def test_blocks_internal_urls(url):
    assert await ssrf_check(url) is True


async def test_allows_public_ip():
    assert await ssrf_check("http://8.8.8.8") is False


async def test_blocks_domain_resolving_to_private_ip(monkeypatch):
    def fake_getaddrinfo(host, port, *args, **kwargs):
        return [(None, None, None, None, ("10.0.0.5", 0))]

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)
    assert await ssrf_check("http://innocent-looking.com") is True