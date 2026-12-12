# Link Preview API

A small FastAPI service that returns preview data (title, description, image) for a URL.

## Requirements
- Python 3.12+
- [uv](https://docs.astral.sh/uv/) (install: `curl -LsSf https://astral.sh/uv/install.sh | sh`)

## Setup
    git clone <your-repo-url>
    cd link-preview-api
    uv sync

`uv sync` creates a virtual environment and installs every dependency from `uv.lock`.

## Run the server
    uv run fastapi dev src/link_preview_api/main.py

The server runs at http://127.0.0.1:8000 and reloads when you save a file.

## Endpoints
| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Returns a basic API message |

Interactive docs for every endpoint are at http://127.0.0.1:8000/docs.

## Project structure
    src/link_preview_api/main.py   # FastAPI app and routes
    pyproject.toml                 # Dependencies (like a Gemfile)
    uv.lock                        # Locked versions (like Gemfile.lock)