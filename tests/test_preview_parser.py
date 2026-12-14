from link_preview_api.preview_parser import extract_tags
from link_preview_api.preview_parser import ssrf_check
import pytest

def test_extract_tags_full_og_output():
    html_string = """
    <html>
        <head>
            <title>Test Page</title>
            <meta property="og:title" content="Open Graph Title">
            <meta property="og:description" content="Open Graph Description">
            <meta property="og:image" content="/images/og-image.jpg">
            <meta property="og:site_name" content="Test Site">
            <meta property="og:url" content="https://example.com/home-page">
        </head>
        <body>
            <h1>Hello, World!</h1>
        </body>
    </html>
    """
    page_url = "https://example.com/test-page"
    expected_output = {
        "title": "Open Graph Title",
        "description": "Open Graph Description",
        "image": "https://example.com/images/og-image.jpg",
        "site_name": "Test Site",
        "url": "https://example.com/home-page",
    }
    assert extract_tags(html_string, page_url) == expected_output

def test_title_falls_back_to_title_tag():
    html_string = "<title>Fallback Title</title>"
    assert extract_tags(html_string, "https://example.com")["title"] == "Fallback Title"

def test_description_falls_back_to_meta_description():
    html_string = "<meta name='description' content='Fallback Description'>"
    assert extract_tags(html_string, "https://example.com")["description"] == "Fallback Description"

def test_absolute_og_image_url_is_unchanged():
    html_string = "<meta property='og:image' content='https://example.com/images/fallback-image.jpg'>"
    assert extract_tags(html_string, "https://example.com")["image"] == "https://example.com/images/fallback-image.jpg"

def test_image_falls_back_to_twitter_image():
    html_string = "<meta name='twitter:image' content='/images/fallback.jpg'>"
    assert extract_tags(html_string, "https://example.com")["image"] == "https://example.com/images/fallback.jpg"

def test_image_is_none_when_missing():
    assert extract_tags("<html></html>", "https://example.com")["image"] is None

def test_url_falls_back_to_page_url():
    assert extract_tags("<html></html>", "https://example.com/page")["url"] == "https://example.com/page"

def test_site_name_is_none_when_missing():
    assert extract_tags("<html></html>", "https://example.com")["site_name"] is None

@pytest.mark.parametrize("url", [
    "http://localhost",
    "http://127.0.0.1:8000",
    "http://10.0.0.5",
    "http://192.168.1.1",
    "http://169.254.169.254/latest/meta-data",  # cloud metadata
    "http://[::1]",
    "http://0.0.0.0",
    "not a url",                                 # no hostname, should fail closed
])
def test_blocks_internal_urls(url):
    assert ssrf_check(url) is True


def test_allows_public_ip():
    assert ssrf_check("http://8.8.8.8") is False
