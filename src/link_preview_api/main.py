from fastapi import FastAPI
from fastapi import HTTPException
import httpx
# import time Remove DICT_CACHE in favour of REDIS caching so time isn't needed.
import asyncio
import os
import redis.asyncio as redis
from link_preview_api.preview_parser import extract_tags
from link_preview_api.schemas import PreviewResponse, BatchResponse, BatchItem, BatchRequest
from link_preview_api.url_check import ssrf_check

MAX_REDIRECTS = 5
CACHE_TTL = 3600  # Cache Time-To-Live in seconds (1 hour)
# DICT_CACHE = {}  # In-memory cache for storing previews
# Remove DICT_CACHE in favour of REDIS caching

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
cache = redis.from_url(REDIS_URL)


app = FastAPI()

async def fetch_preview(url: str) -> PreviewResponse:
    original_url = url  # Store the original URL for caching purposes
    # Check if the URL is already cached and still valid
    # entry = DICT_CACHE.get(original_url)
    cached = await cache.get(f"preview:{original_url}")
    if cached:
        # timestamp, cached_preview = entry
        # if time.time() - timestamp < CACHE_TTL:
        #     return cached_preview
        return PreviewResponse.model_validate_json(cached)

    headers = {"User-Agent": "Mozilla/5.0 (compatible; LinkPreviewBot/0.1)"}
    try:
      async with httpx.AsyncClient() as client: 
        for _ in range(MAX_REDIRECTS + 1): #first fetch isn't a redirect, so we allow one more than the max redirects       
          if await ssrf_check(url):
              raise HTTPException(status_code=400, detail="URL points to a private or internal address")
          r = await client.get(url, headers=headers, follow_redirects=False, timeout=5.0)
          if not r.is_redirect:
            break

          url = str(r.next_request.url)  # Update the URL to the next hop in the redirect chain
        # Raise an exception for HTTP errors
        else:
          # DICT_CACHE[original_url] = None  # Cache the failure to prevent repeated attempts
          raise HTTPException(status_code=502, detail=f"Too many redirects (>{MAX_REDIRECTS})")
        
        r.raise_for_status()
    except httpx.RequestError as e:
        raise HTTPException(status_code=502, detail=f"Could not reach URL: {type(e).__name__}")
    except httpx.HTTPStatusError as e:
        # raise HTTPException(status_code=e.response.status_code, detail=f"HTTP error: {e.response.text}")
        raise HTTPException(status_code=502, detail=f"Upstream returned error: {e.response.status_code} - {e.response.reason_phrase}") 

    result = PreviewResponse(**extract_tags(r.text, str(r.url)))  # Cache the successful preview
    # DICT_CACHE[original_url] = (time.time(), result)
    await cache.set(f"preview:{original_url}", result. model_dump_json(), ex=CACHE_TTL)
    # return DICT_CACHE[url]  # Return the cached preview
    return result  # Return the cached preview
    # return extract_tags(r.text, str(r.url))

async def fetch_one(url: str) -> BatchItem:
    try:
        response = await fetch_preview(url)
        return BatchItem(url=url, response = response)
    except HTTPException as e:
        return BatchItem(url=url, error = e.detail)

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
@app.get("/preview", response_model = PreviewResponse)
async def preview(url: str):
    return await fetch_preview(url)
  

#post request because we are sending a list of urls in the request body as json. For example {"urls": ["https://a.com", "https://b.com"]}
@app.post("/preview/batch", response_model=BatchResponse)
async def preview_batch(req: BatchRequest):
    results = await asyncio.gather(*[fetch_one(u) for u in req.urls]) # * unpacking operator. Spreads list out into separate arguments
    # results = [await fetch_one(u) for u in req.urls]
    # gather puts the tasks on the loop first, then await pauses preview_batch'
    # gather makes task out of the coroutine fetch_one functions
    # equivalent of this task = asyncio.create_task(fetch_one(u))
    # create_task does two things:

    # Wraps the coroutine in a Task object, which tracks whether it's done and holds its result or error.
    # Puts that task in the event loop's queue to be run.
    # equivalent of--->
#     tasks = [asyncio.create_task(fetch_one(u)) for u in req.urls]  # all queued
    # results = [await t for t in tasks]                          # collect in order. awaits one at a time. 
    
    return BatchResponse(previews=results)
    # # Step 1: call fetch_one for each URL. This only CREATES paused coroutines; no code inside runs yet.
    # coros = [fetch_one("a.com"), fetch_one("b.com")]

    # # Step 2: * unpacks the list, so this is the same as gather(coro_a, coro_b)
    # pending = asyncio.gather(*coros)

    # # Step 3: gather actually RUNS them, together, on the event loop. gather queues the work
    # results = await pending
    # # results == [BatchItem(a), BatchItem(b)]
    # coros = []
    # for u in req.urls:
    #     coros.append(fetch_one(u))       # no await: just collect the to-dos

    # results = await asyncio.gather(*coros)   # run them all together
    # return BatchResponse(results=results)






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
# curl -X POST http://127.0.0.1:8000/preview/batch \
# curl -X POST http://127.0.0.1:8000/preview/batch \
#   -H "Content-Type: application/json" \
#   -d '{"urls": ["https://example.com", "https://www.python.org", "http://127.0.0.1"]}'