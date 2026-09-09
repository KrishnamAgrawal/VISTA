from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "message": "VISTA Backend API is running."}

def test_analyze_image():
    # Create a dummy file
    files = {'file': ('test_image.jpg', b'dummy content', 'image/jpeg')}
    response = client.post("/api/analyze", files=files)
    
    assert response.status_code == 200
    data = response.json()
    assert "description" in data
    assert "test_image.jpg" in data["description"]
    assert "priority" in data
