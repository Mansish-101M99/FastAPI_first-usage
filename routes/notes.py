
from fastapi import APIRouter 
from fastapi import FastAPI, Request 
from fastapi.responses import HTMLResponse 
from fastapi.templating import Jinja2Templates 
from models.note_model import Note 
from configs.db import concn 
from schemas.notes import note_entity, Note_log_info 

note = APIRouter()
templates = Jinja2Templates(directory="templates") 


@note.get("/", response_class=HTMLResponse)  
async def read_root(reqst: Request):
    try:
        # Find all notes and convert cursor to list
        cursor = concn.Notes.notes.find({})
        notes = list(cursor)
        # Transform the notes for template
        newDocs = [
            {
                "id": str(note["_id"]),
                "title": note["title"],
                "desc": note["desc"],
                "important": note["important"]
            } 
            for note in notes
        ]
        return templates.TemplateResponse("index.html", {
            "request": reqst,
            "newDocs": newDocs
        })
    except Exception as e:
        print(f"Error fetching notes: {e}")
        return templates.TemplateResponse("index.html", {
            "request": reqst,
            "newDocs": [],
            "error": "Failed to fetch notes"
        })



@note.post("/")
async def create_note(reqst: Request):
    try:
        # Get form data
        form = await reqst.form()
        form_dct = dict(form)
        form_dct["important"] = form_dct.get("important", "off") == "on"
        
        # Insert the new note
        await concn.Notes.notes.insert_one(form_dct)
        
        # Fetch all notes including the new one
        cursor = concn.Notes.notes.find({})
        notes = list(cursor)
        
        # Transform the notes for template
        newDocs = [
            {
                "id": str(note["_id"]),
                "title": note["title"],
                "desc": note["desc"],
                "important": note["important"]
            } 
            for note in notes
        ]
        
        return templates.TemplateResponse("index.html", {
            "request": reqst,
            "newDocs": newDocs,
            "message": "Note created successfully!"
        })
    except Exception as e:
        print(f"Error creating note: {e}")
        return templates.TemplateResponse("index.html", {
            "request": reqst,
            "newDocs": [],
            "error": f"Failed to create note: {str(e)}"
        }, status_code=500)



@note.get("/hello")
async def say_hello():
    return {"msg": "Hello There.."}
    

