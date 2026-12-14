from pydantic import BaseModel

class PreviewResponse(BaseModel):
    title: str | None = None
    description: str | None = None
    image: str | None = None
    site_name: str | None = None
    url: str