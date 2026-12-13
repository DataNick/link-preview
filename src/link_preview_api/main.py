from fastapi import FastAPI
from fastapi import HTTPException
import httpx
from bs4 import BeautifulSoup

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

# a GET request can be cached by browsers and CDNs, so we can use it for link previews.
@app.get("/preview")
def preview(url: str):
    try:
        r = httpx.get(url, follow_redirects=True, timeout=10.0)
        r.raise_for_status()  # Raise an exception for HTTP errors
    except httpx.RequestError as e:
        raise HTTPException(status_code=400, detail=f"Request error: {e}")
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=f"HTTP error1: {e.response.text}") 
    # r = httpx.get(url, follow_redirects=True, timeout=10.0)
    soup = BeautifulSoup(r.text, "html.parser")
    title = soup.title.string if soup.title else "No title found"
    # return soup.title.string
    return {"url": url, "title": title, "preview": soup.prettify()}
    # return {"url": url, "preview": f"Preview for {url} would be generated here."}

# curl "http://127.0.0.1:8000/preview?url=https://www.linkedin.com/"
# curl "http://127.0.0.1:8000/preview?url=https://ca.yahoo.com/"

    