
from fastapi import APIRouter, Request, HTTPException, status, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from typing import List, Dict, Any
from bson import ObjectId
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorClient

from models.note_model import Note
from configs.db import MONGO_URI  # Import the URI directly
from schemas.notes import note_entity, Note_log_info

# Create async MongoDB client
mongo_client = AsyncIOMotorClient(MONGO_URI)
db = mongo_client.Notes  # Connect to the Notes database

note = APIRouter()
templates = Jinja2Templates(directory="templates")

async def fetch_all_notes() -> List[Dict[str, Any]]:
    """Helper function to fetch and transform all notes"""
    try:
        notes = []
        cursor = db.notes.find({}).sort('created_at', -1)  # Sort by creation date, newest first
        async for note in cursor:
            notes.append({
                "id": str(note["_id"]),
                "title": note["title"],
                "desc": note["desc"],
                "important": note.get("important", False)
            })
        return notes
    except Exception as e:
        print(f"Error fetching notes: {str(e)}")  # Debug print
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching notes: {str(e)}"
        )


@note.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    """Display the home page with all notes"""
    try:
        notes = await fetch_all_notes()
        return templates.TemplateResponse("index.html", {
            "request": request,
            "newDocs": notes
        })
    except HTTPException as he:
        return templates.TemplateResponse("index.html", {
            "request": request,
            "newDocs": [],
            "error": he.detail
        }, status_code=he.status_code)
    except Exception as e:
        return templates.TemplateResponse("index.html", {
            "request": request,
            "newDocs": [],
            "error": f"An unexpected error occurred: {str(e)}"
        }, status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)



@note.post("/")
async def create_note(request: Request):
    """Create a new note and return to the home page"""
    try:
        # Get form data and validate
        form = await request.form()
        form_data = dict(form)

        # Validate required fields
        if not form_data.get("title"):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Title is required")
        if not form_data.get("desc"):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Description is required")

        # Prepare note data
        note_data = {
            "title": form_data["title"].strip(),
            "desc": form_data["desc"].strip(),
            "important": form_data.get("important", "off") == "on",
            "created_at": datetime.utcnow()
        }

        try:
            # Insert the new note
            result = await db.notes.insert_one(note_data)
            if not result.inserted_id:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to create note"
                )
            
            # Redirect to home page with success message
            response = RedirectResponse(url="/?success=true", status_code=status.HTTP_303_SEE_OTHER)
            return response
            
        except Exception as e:
            print(f"Error creating note: {str(e)}")  # Debug print
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error creating note: {str(e)}"
            )
            
    except HTTPException as he:
        # Re-render the form with the error
        notes = await fetch_all_notes()
        return templates.TemplateResponse(
            "index.html",
            {
                "request": request,
                "newDocs": notes,
                "error": he.detail,
                "form_data": form_data  # Return the form data so user doesn't lose their input
            },
            status_code=he.status_code
        )
    except HTTPException as he:
        notes = await fetch_all_notes()
        return templates.TemplateResponse("index.html", {
            "request": request,
            "newDocs": notes,
            "error": he.detail
        }, status_code=he.status_code)
    except Exception as e:
        return templates.TemplateResponse("index.html", {
            "request": request,
            "newDocs": [],
            "error": f"An unexpected error occurred: {str(e)}"
        }, status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)



@note.get("/hello")
async def say_hello():
    return {"msg": "Hello There.."}
    

