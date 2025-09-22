
from fastapi import APIRouter, Request, HTTPException, status, Response
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse 
from fastapi.templating import Jinja2Templates

from typing import List, Dict, Any
from bson import ObjectId 

from datetime import datetime, timedelta, timezone 
from motor.motor_asyncio import AsyncIOMotorClient
import io, json 

from models.note_model import Note
from configs.db import MONGO_URI  # Import the URI directly
from schemas.notes import note_entity, Note_log_info 


IST = timezone(timedelta(hours=5, minutes=30)) 

# Create async MongoDB client
mongo_client = AsyncIOMotorClient(MONGO_URI)
db = mongo_client.Notes  # Connect to the Notes database

note = APIRouter()
templates = Jinja2Templates(directory="templates")


async def fetch_all_notes(sort: str = "date") -> List[Dict[str, Any]]:
    """Helper function to fetch and transform all notes"""
    try:
        if sort == "az":
            cursor = db.notes.find({}).sort("title", 1)
        else:
            cursor = db.notes.find({}).sort("created_at", -1)    # Sort by creation date, newest first 
        
        notes = [n async for n in cursor]
        return note_entity(notes)
    
    except Exception as e:
        print(f"Error fetching notes: {str(e)}")  # Debug print
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching notes: {str(e)}")




@note.get("/search_suggestions")
async def search_suggestions(query: str = ""):
    if not query.strip():
        return []
    # cursor = db.notes.find({"title": {"$regex": f"^{query}", "$options": "i"}}).limit(5) 
    cursor = db.notes.find({"title": {"$regex": f"^{query}", "$options": "i"}}) 
    result = [n["title"] async for n in cursor] 
    return result 




@note.get("/", response_class=HTMLResponse)
async def read_root(request: Request, sort: str = "date"):
    """Display the home page with all notes"""
    try: 
        notes = await fetch_all_notes(sort) 
        return templates.TemplateResponse("index.html", {"request": request, "newDocs": notes, "sort": sort}) 
    
    except HTTPException as he:
        return templates.TemplateResponse("index.html", {
            "request": request, "newDocs": [], "error": he.detail}, 
            status_code=he.status_code)
    
    except Exception as e:
        return templates.TemplateResponse("index.html", {
            "request": request, "newDocs": [], "error": f"An unexpected error occurred: {str(e)}"},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)


@note.get("/search", response_class=HTMLResponse)
async def search_notes(request: Request, query: str = ""):
    """Search notes by title and description"""
    try:
        if not query.strip():
            return RedirectResponse(url="/")
            
        # Search in both title and description using case-insensitive regex
        cursor = db.notes.find({
            "$or": [
                {"title": {"$regex": query, "$options": "i"}},
                {"desc": {"$regex": query, "$options": "i"}}
            ]
        }).sort("created_at", -1)
        
        notes = [n async for n in cursor]
        return templates.TemplateResponse("index.html", {
            "request": request,
            "newDocs": note_entity(notes),
            "search_query": query,
            "result_count": len(notes)
        })
    except Exception as e:
        return templates.TemplateResponse("index.html", {
            "request": request,
            "newDocs": [],
            "error": f"Error searching notes: {str(e)}",
            "search_query": query
        }, status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)




@note.get("/important", response_class=HTMLResponse)
async def important_notes(request: Request, sort: str = "date"):
    try:
        if sort == "az":
            cursor = db.notes.find({"important": True}).sort("title", 1) 
        else:
            cursor = db.notes.find({"important": True}).sort("created_at", -1) 

        notes = [n async for n in cursor]
        return templates.TemplateResponse("index.html", {"request": request, "newDocs": note_entity(notes), "sort": sort})
    
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
                            detail=f"Error fetching important notes: {str(e)}") 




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
            "created_at": datetime.now(IST)  
            # "created_at": datetime.now(timezone.utc) 
        }

        try:
            # Insert the new note
            result = await db.notes.insert_one(note_data)
            if not result.inserted_id:
                raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to create note")
            # Redirect to home page with success message
            response = RedirectResponse(url="/?success=true", status_code=status.HTTP_303_SEE_OTHER)
            return response
            
        except Exception as e:
            print(f"Error creating note: {str(e)}")  # Debug print
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Error creating note: {str(e)}") 
            
    except HTTPException as he:
        # Re-render the form with the error
        notes = await fetch_all_notes()
        return templates.TemplateResponse("index.html", {
                "request": request,
                "newDocs": notes,
                "error": he.detail,
                "form_data": form_data  # Return the form data so user doesn't lose their input
            }, status_code=he.status_code) 
    
    except Exception as e:
        return templates.TemplateResponse("index.html", {
            "request": request,
            "newDocs": notes,
            # "newDocs": [],
            "error": f"An unexpected error occurred: {str(e)}",
            "form_data": form_data 
        }, status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)




@note.post("/update/{id}")
async def update_notes(id: str, request: Request):
    """Updating an existing note"""
    form = await request.form() 
    form_data = dict(form) 

    try:
        note_in = Note(title=form_data.get("title", "").strip(),
                       desc=form_data.get("desc", "").strip(),
                       important=form_data.get("important", "off") == "on",
                       created_at=form_data.get("created_at", "").strip())
        
        update_data = note_in.model_dump() 
        # update_data["updated_at"] = datetime.now(timezone.utc) 
        update_data["updated_at"] = datetime.now(IST)  
        result = await db.notes.update_one(
            {"_id": ObjectId(id)}, {"$set": update_data} )

        if result.matched_count == 0:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found") 
        
        return RedirectResponse(url="/?updated=true", status_code=status.HTTP_303_SEE_OTHER) 
    
    except HTTPException as he:
        notes = await fetch_all_notes() 
        return templates.TemplateResponse("index.html", {
            "request": request, "newDocs": notes, "error": he.detail, "form_data": form_data
        }, status_code=he.status_code) 
    
    except Exception as e:
        notes = await fetch_all_notes() 
        return templates.TemplateResponse("index.html", {
            "request": request, "newDocs": notes, "error": f"Unexpected error: {str(e)}", "form_data": form_data 
        }, status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)




@note.get("/delete/{id}")
async def delete_note(id: str):
    try:
        result = await db.notes.delete_one({"_id": ObjectId(id)}) 
        if result.deleted_count == 0:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")
        return RedirectResponse(url="/?deleted=true", status_code=status.HTTP_303_SEE_OTHER)
    
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
                            detail=f"Error deleting note : {str(e)}") 




@note.get("/download/{note_id}")
async def download_note(note_id: str, format: str = "json"):
    note_data = await db.notes.find_one({"_id": ObjectId(note_id)}) 
    if not note_data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found") 
    
    if not note_data:
        raise HTTPException(status_code=404, detail="Note not found")

    if format == "text":
        content = (
            f"Title : {note_data.get('title', '')}\n"
            f"Description : {note_data.get('desc', '')}\n"
            f"Important : {note_data.get('important', False)}\n"
            f"Created at : {note_data.get('created_at', '')}\n"
            f"Updated at : {note_data.get('updated_at', '')}"
        )
        filename, media = f"note_{note_id}.txt", "text/plain"
        data = content.encode("utf-8")
    else:
        # Get the first item since note_entity returns a list
        content = json.dumps(note_entity(note_data)[0], default=str, indent=2)
        filename, media = f"note_{note_id}.json", "application/json"
        data = content.encode("utf-8")
    
    return StreamingResponse(io.BytesIO(data), media_type=media, headers={"content-disposition": f"attachment; filename={filename}"})




@note.get("/share/all", response_class=HTMLResponse)
async def share_all(request: Request):
    notes = [n async for n in db.notes.find().sort("created_at", -1)] 
    return templates.TemplateResponse("share_all.html", {"request": request, "notes": note_entity(notes)})  



@note.get("/share/{note_id}", response_class=HTMLResponse)
async def share_note(note_id: str, request: Request):
    try:
        note_data = await db.notes.find_one({"_id": ObjectId(note_id)}) 
        if not note_data:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found") 
        
        return templates.TemplateResponse(
            "share_note.html", 
            {"request": request, "note": note_entity([note_data])})
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error sharing note: {str(e)}")




@note.get("/hello")
async def say_hello():
    return {"msg": "Hello There.."}
    

