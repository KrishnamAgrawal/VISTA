from fastapi import FastAPI, File, UploadFile

app = FastAPI(title="VISTA Backend API")

@app.get("/")
def read_root():
    return {"status": "ok", "message": "VISTA Backend API is running."}

@app.post("/api/analyze")
async def analyze_image(file: UploadFile = File(...)):
    # Dummy implementation for Phase 1
    # We will replace this with OpenAI vision logic in Phase 2
    return {
        "description": f"Dummy description: A simulated scene with a {file.filename}.",
        "priority": 0.5
    }
