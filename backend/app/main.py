import os
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from io import BytesIO
from typing import Dict, List

from .pdf_utils import extract_text_from_pdf, split_questions, generate_chapter_pdf, extract_solutions_from_mark_scheme
from .classifier import classify_all
from .chapter_data import CHAPTERS

app = FastAPI(title="IGCSE CS Chapter Sorter API", version="1.1.0")

# For live deployment, set FRONTEND_ORIGIN in Render after Vercel deploy.
# Example: https://your-project.vercel.app
frontend_origin = os.getenv("FRONTEND_ORIGIN", "*")
allow_origins = [origin.strip() for origin in frontend_origin.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Simple demo session storage. For many users, replace this with DB/storage.
SESSION = {"questions": []}

class OverrideRequest(BaseModel):
    question_id: str
    chapter: str

@app.get("/")
def root():
    return {"ok": True, "message": "IGCSE CS Chapter Sorter API is running"}

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.get("/chapters")
def chapters():
    return CHAPTERS

@app.post("/upload")
async def upload_pdf(
    file: UploadFile = File(...),
    mark_scheme: UploadFile = File(None)
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a PDF file.")

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="The uploaded PDF is empty.")

    pages = extract_text_from_pdf(file_bytes)
    
    # Extract solutions from mark scheme if provided
    solutions = {}
    if mark_scheme and mark_scheme.filename:
        mark_scheme_bytes = await mark_scheme.read()
        if mark_scheme_bytes:
            solutions = extract_solutions_from_mark_scheme(mark_scheme_bytes)
    
    # Split into questions
    questions = split_questions(pages)
    classified = classify_all(questions)
    
    # Add solutions to questions
    for q in classified:
        q_num = q.get('number')
        if q_num and str(q_num) in solutions:
            q['solution'] = solutions[str(q_num)]
        else:
            q['solution'] = None
    
    SESSION["questions"] = classified

    grouped: Dict[str, List[dict]] = {}
    for q in classified:
        grouped.setdefault(q["primary_chapter"], []).append(q)

    return {
        "filename": file.filename,
        "total_pages": len(pages),
        "total_questions": len(classified),
        "questions": classified,
        "grouped": grouped,
    }

@app.post("/override")
def override(req: OverrideRequest):
    found = False
    for q in SESSION["questions"]:
        if q["id"] == req.question_id:
            q["primary_chapter"] = req.chapter
            q["confidence"] = 100
            found = True
            break
    if not found:
        raise HTTPException(status_code=404, detail="Question not found")
    return {"ok": True, "question_id": req.question_id, "chapter": req.chapter}

@app.get("/download/{chapter_name}")
def download_chapter(chapter_name: str, include_answers: bool = True):
    # Decode URL-encoded chapter name
    from urllib.parse import unquote
    chapter_name = unquote(chapter_name)
    
    # Find questions matching this chapter
    questions = [q for q in SESSION["questions"] if q["primary_chapter"] == chapter_name]
    if not questions:
        raise HTTPException(status_code=404, detail=f"No questions found for chapter: {chapter_name}")
    
    pdf = generate_chapter_pdf(chapter_name, questions, include_answers=include_answers)
    filename = chapter_name.replace(" ", "_").replace("/", "-") + ".pdf"
    return StreamingResponse(
        BytesIO(pdf),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )

@app.get("/download-all")
def download_all(include_answers: bool = True):
    questions = SESSION["questions"]
    if not questions:
        raise HTTPException(status_code=404, detail="No PDF processed yet.")
    pdf = generate_chapter_pdf("All Classified Questions", questions, include_answers=include_answers)
    return StreamingResponse(
        BytesIO(pdf),
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=All_Classified_Questions.pdf"},
    )
