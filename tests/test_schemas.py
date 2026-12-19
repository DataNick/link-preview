import pytest
from pydantic import ValidationError
from link_preview_api.preview_parser import extract_tags
from link_preview_api.schemas import PreviewResponse, BatchItem, BatchRequest, BatchResponse


def test_parser_output_matches_preview_response_model():
    html = '<meta property="og:title" content="Hi">'
    PreviewResponse(**extract_tags(html, "https://example.com"))

def test_preview_response_url_is_required():
    with pytest.raises(ValidationError):
        PreviewResponse(title="x")


def test_preview_response_other_fields_are_optional():
    response = PreviewResponse(url="https://example.com")
    assert response.image is None

def test_batch_item_other_fields_are_optional():
    response = BatchItem(url="https://example.com")
    assert response.error is None

def test_batch_item_url_is_required():
    with pytest.raises(ValidationError):
        BatchItem(error="x")

def test_batch_request_returns_a_list():
    response = BatchRequest(urls=["https://example.com","https://www.google.com","https://www.yahoo.com"])
    assert response.urls == ["https://example.com","https://www.google.com","https://www.yahoo.com"]

def test_batch_request_urls_is_required():
    with pytest.raises(ValidationError):
        BatchRequest()

def test_batch_response_returns_a_list():
    response = BatchResponse(previews=[BatchItem(url="https://example.com"),BatchItem(url="https://www.google.com"),BatchItem(url="https://www.yahoo.com")])
    assert len(response.previews) == 3

def test_batch_response_previews_is_required():
    with pytest.raises(ValidationError):
        BatchResponse()
    