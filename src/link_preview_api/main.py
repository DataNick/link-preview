from fastapi import FastAPI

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
