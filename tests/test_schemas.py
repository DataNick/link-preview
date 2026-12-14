import pytest
from pydantic import ValidationError
from link_preview_api.preview_parser import extract_tags
from link_preview_api.schemas import PreviewResponse


def test_parser_output_matches_response_model():
    html = '<meta property="og:title" content="Hi">'
    PreviewResponse(**extract_tags(html, "https://example.com"))

def test_url_is_required():
    with pytest.raises(ValidationError):
        PreviewResponse(title="x")


def test_other_fields_are_optional():
    response = PreviewResponse(url="https://example.com")
    assert response.image is None