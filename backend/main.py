from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from backend.auth import router as auth_router

app = FastAPI(title="Biometric Authentication Gateway")

# Allow CORS if needed
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API routes
app.include_router(auth_router, prefix="/api")

# Mount static frontend
# Note: Since the static dir is mounted at /, "index.html" is automatically served if present.
# In this case we have login.html in frontend. We'll map / -> login.html via redirect or default.

from fastapi.responses import RedirectResponse

@app.get("/")
def default_route():
    return RedirectResponse(url="/login.html")

app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
