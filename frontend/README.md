# Personalized Health AI Frontend

React + Vite frontend for the FastAPI backend.

## Run
```bash
cd personalized_health_frontend
npm install
cp .env.example .env
npm run dev
```
Open `http://127.0.0.1:5173`.

If backend is on another machine, edit `.env`:
```env
VITE_API_BASE_URL=http://YOUR_SERVER_IP:8000
```

## CORS patch for backend
Add this after `app = FastAPI(...)` in backend `app/main.py` if browser calls fail:
```python
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
```
