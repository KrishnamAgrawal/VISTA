from fastapi import FastAPI

app = FastAPI(title="VISTA Backend API")

@app.get("/")
def read_root():
    return {"status": "ok", "message": "VISTA Backend API is running."}
