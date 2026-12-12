from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def root():
    return {"message": "Welcome to the Link Preview API!"}

@app.get("/health")
def health():
    return {"ok": True}
