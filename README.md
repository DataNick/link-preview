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

## Run the server
    uv run fastapi dev src/link_preview_api/main.py

The server runs at http://127.0.0.1:8000 and reloads when you save a file.

## Endpoints
| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Returns a welcome message |
| GET | `/health` | Health check, returns `{"ok": true}` |
| GET | `/preview?url=...` | Returns preview data for the given URL |

Interactive docs for every endpoint are at http://127.0.0.1:8000/docs.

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
