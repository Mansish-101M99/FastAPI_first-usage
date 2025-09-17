
from fastapi import FastAPI 
from fastapi.staticfiles import StaticFiles 

from routes.notes import note  

app = FastAPI(
    title="Noter Application",
    description="A simple note-taking application using FastAPI",
    version="1.0.0")

app.include_router(note, tags=["notes"])  # Removed prefix to use root endpoint
app.mount("/static", StaticFiles(directory="static"), name="static") 

