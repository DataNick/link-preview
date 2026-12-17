from fastapi import FastAPI
from fastapi import HTTPException
import httpx
import asyncio
from link_preview_api.preview_parser import extract_tags
from link_preview_api.schemas import PreviewResponse
from link_preview_api.url_check import ssrf_check

app = FastAPI()

@app.get("/")
def root():
    return {"message": "Welcome to the Link Preview API!"}

# @ is a decorator that registers the function with the app instance (server).
# whenever a request to /health runs, run the health() function and return the response.
# it's functionally equivalent to:
# def health(): ...
# health = app.get("/health")(health)

@app.get("/health")
def health():
    return {"ok": True}

@app.get("/items/{item_id}")
def read_item(item_id: int):  
    return {"item_id": "The item_id is: " + str(item_id)}

# a GET request can be cached by browsers and CDNs, so we can use it for link previews.
@app.get("/preview", response_model=PreviewResponse)
async def preview(url: str):
    if await ssrf_check(url):
      raise HTTPException(status_code=400, detail="URL points to a private or internal address")
    try:
        headers = {"User-Agent": "Mozilla/5.0 (compatible; LinkPreviewBot/0.1)"}
        async with httpx.AsyncClient() as client:
            # Redirects get around your check. follow_redirects=True means a public URL can redirect to http://169.254.169.254, 
            # and ssrf_check never sees it. That's a good next task: turn redirects off and check each hop yourself.
            # TODO(security): follow_redirects=True bypasses ssrf_check. A public URL can
            # redirect to an internal address (e.g. http://169.254.169.254). Fix: set
            # follow_redirects=False, loop manually, and run ssrf_check on each Location hop.
            r = await client.get(url, headers=headers, follow_redirects=True, timeout=5.0)
            r.raise_for_status()  # Raise an exception for HTTP errors
    except httpx.RequestError as e:
        raise HTTPException(status_code=502, detail=f"Could not reach URL: {type(e).__name__}")
    except httpx.HTTPStatusError as e:
        # raise HTTPException(status_code=e.response.status_code, detail=f"HTTP error: {e.response.text}")
        raise HTTPException(status_code=502, detail=f"Upstream returned error: {e.response.status_code} - {e.response.reason_phrase}") 
  
    return extract_tags(r.text, str(r.url))












# {"title":"GitHub · Change is constant. GitHub keeps you ahead. · GitHub",
# "description":"Join the world's most widely adopted, AI-powered developer platform where millions of developers, businesses, and the largest open source community build software that advances humanity.",
# "image":"https://images.ctfassets.net/8aevphvgewt8/76epZKB2wF998m4e4bLLXn/c505f20b00ec70b88b1be5aec42c4be4/OG_image.jpg",
# "site_name":"GitHub",
# "url":"https://github.com/"
# }
    # return {"url": url, "title": extracted_data["title"], "description": extracted_data["description"], "image": extracted_data["image"], "site_name": extracted_data["site_name"], "url": extracted_data["url"], "meta_tags": extracted_data["meta_tags"]}


# return {"url": url, "preview": f"Preview for {url} would be generated here."}

# curl "http://127.0.0.1:8000/preview?url=https://www.linkedin.com/"
# curl "http://127.0.0.1:8000/preview?url=https://ca.yahoo.com/"
# curl "http://127.0.0.1:8000/preview?url=https://github.com"
# curl "http://127.0.0.1:8000/preview?url=http://127.0.0.1:8000"

    