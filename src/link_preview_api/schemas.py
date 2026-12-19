from pydantic import BaseModel

class PreviewResponse(BaseModel):
    title: str | None = None
    description: str | None = None
    image: str | None = None
    site_name: str | None = None
    url: str

class BatchItem(BaseModel):
    url: str
    response: PreviewResponse | None = None
    error: str | None = None

class BatchResponse(BaseModel):
    previews: list[BatchItem]

class BatchRequest(BaseModel):
    urls: list[str]