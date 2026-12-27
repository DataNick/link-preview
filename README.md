# Link Preview API

A small FastAPI service that returns preview data (title, description, image) for a URL.

## Requirements
- Python 3.12+
- [uv](https://docs.astral.sh/uv/) (install: `curl -LsSf https://astral.sh/uv/install.sh | sh`)

## Setup
    git clone https://github.com/DataNick/link_preview_api.git
    cd link-preview-api
    uv sync

`uv sync` creates a virtual environment and installs every dependency from `uv.lock`.

## Endpoints
| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Returns a welcome message |
| GET | `/health` | Health check, returns `{"ok": true}` |
| GET | `/preview?url=...` | Returns preview data for the given URL |

Interactive docs for every endpoint are at http://127.0.0.1:8000/docs.

## Start Redis
The API caches previews in Redis. With Docker running:
```bash
docker run -d --name redis -p 6379:6379 redis:7
```
If the container already exists, use `docker start redis`.

Previews are cached for 1 hour. Set `REDIS_URL` to use a different Redis server (default: `redis://localhost:6379`).

To stop it, and to start it again later:
```bash
docker stop redis
docker start redis
```

### Example
```
curl "http://127.0.0.1:8000/preview?url=https://github.com"
```

```json
{
  "title": "GitHub: Let's build from here",
  "description": "GitHub is where over 100 million developers shape the future of software...",
  "image": "https://github.githubassets.com/assets/campaign-social.png",
  "site_name": "GitHub",
  "url": "https://github.com/"
}
```
Fields that a page doesn't provide come back as `null`.

### How fields are chosen
| Field | First choice | Fallback |
|-------|--------------|----------|
| `title` | `og:title` | `title` tag |
| `description` | `og:description` | `meta name="description"` |
| `image` | `og:image` | `twitter:image` |
| `site_name` | `og:site_name` | none |
| `url` | `og:url` | the fetched URL after redirects |

Relative image paths are converted to full URLs.

### Errors
| Status | Meaning |
|--------|---------|
| 422 | The `url` parameter is missing |
| 502 | The target site couldn't be reached or returned an error |

## Tests
```
uv run pytest
```

The parser is tested with small HTML snippets, so tests don't need the network.

## Project structure
```
src/link_preview_api/
    main.py             # FastAPI app and routes
    preview_parser.py   # Extracts preview fields from HTML
tests/
    test_preview_parser.py
pyproject.toml          # Project metadata and dependencies
uv.lock                 # Locked dependency versions
```

## Performance

`POST /preview/batch` with 20 URLs, one of which (`httpbin.org/delay/3`) always takes 3 seconds. Measured locally with `time curl`.

| Strategy | Cold cache | Warm cache |
|---|---|---|
| Sequential (`await` in a loop) | 6.6 s | 0.14 s |
| Concurrent (`asyncio.gather`) | **3.4 s** | **0.13 s** |

**What this shows**
- **Concurrency halves cold latency.** Fetches overlap, so a batch takes about as long as its slowest URL instead of the sum of all of them.
- **Caching removes the network entirely.** Repeat requests are served from an in-memory cache (1-hour TTL), about 50× faster than sequential.
- **Async helps with waiting, not computing.** With a warm cache there's no I/O to overlap, so sequential and concurrent perform the same.

**How to reproduce**
```bash
uvicorn link_preview_api.main:app        # restart to clear the cache
time curl -s -X POST localhost:8000/preview/batch \
  -H "Content-Type: application/json" -d @urls.json > /dev/null
```

**Next steps:** cap concurrency with `asyncio.Semaphore`, share one `httpx.AsyncClient` per batch, and move the cache to Redis.

## Running with Docker

```bash
docker build -t link-preview .
docker run --rm -p 8000:8000 link-preview
```

The API is then available at http://localhost:8000 (try `/health`, or the interactive docs at `/docs`).

The image uses `python:3.14-slim` and installs dependencies with `uv sync --frozen` from `uv.lock`, so the container runs the same versions as local development. Dependencies are installed in their own layer, so rebuilding after a code change takes seconds.

## Run it

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/).

```bash
docker compose up --build
```

Then open http://localhost:8000/docs to try the API.

This starts two containers:

- **api**: the FastAPI app, on port 8000
- **redis**: the cache for link previews

Stop everything with `docker compose down`.

### Developing

Rebuild and restart the API each time you save a file:

```bash
docker compose up --build --watch
```

### Configuration

| Variable | What it does | Value in Compose |
|---|---|---|
| `REDIS_URL` | Where to find Redis | `redis://redis:6379` |

<!-- ## Running locally

```bash
uv sync
uv run uvicorn link_preview_api.main:app --app-dir src --reload
```

## Run the server
    uv run fastapi dev src/link_preview_api/main.py

The server runs at http://127.0.0.1:8000 and reloads when you save a file. -->

## Next steps

### To finish
- [ ] Limit how many URLs a batch fetches at once (`asyncio.Semaphore`)
- [ ] Tests: redirects, too many redirects, blocked internal addresses, timeouts, and a batch where one URL fails
- [ ] Run the tests on every push with GitHub Actions
- [ ] Measure p95 latency with k6, cache off and on, and add the numbers here
- [ ] Write up what I chose and why

### To make it sturdier
- [ ] Keep working when Redis is down (treat it as a cache miss)
- [ ] Stampede protection: if many requests want the same uncached URL, fetch it once
- [ ] Share one `httpx.AsyncClient` across requests, using FastAPI's lifespan
- [ ] Close the DNS rebinding gap: connect to the same IP address that was checked
- [ ] Cap the response size and only parse HTML

### Cleanup
- [ ] Remove the old `DICT_CACHE` comments and the `/items` practice route