"""FastAPI backend for the Student Management System."""

import json
import os
import sqlite3
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException, Query, status

import database
from schemas import (
    AskRequest,
    AskResponse,
    DeleteResponse,
    StudentCreate,
    StudentResponse,
    StudentUpdate,
)

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")

TAGS_METADATA = [
    {
        "name": "Health",
        "description": "Service status and Swagger UI entry point.",
    },
    {
        "name": "Students",
        "description": "Create, read, update, and delete student records in SQLite.",
    },
    {
        "name": "AI Assistant",
        "description": "Query student records in natural language using a local Ollama model.",
    },
]


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize the SQLite database on application startup."""
    database.init_db()
    yield


app = FastAPI(
    title="Student Management System API",
    description=(
        "A clean FastAPI + SQLite CRUD backend for managing student records, "
        "with an optional local Ollama AI query endpoint (`/ask`)."
    ),
    version="1.0.0",
    openapi_tags=TAGS_METADATA,
    lifespan=lifespan,
)


@app.get("/", tags=["Health"])
def health_check() -> dict[str, str]:
    """Verify that the API server is running."""
    return {
        "status": "running",
        "message": "Student Management System API is healthy",
        "docs": "/docs",
    }


@app.post(
    "/students",
    response_model=StudentResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Students"],
)
def create_student(student: StudentCreate) -> dict:
    """Create a new student record."""
    try:
        return database.create_student(student)
    except sqlite3.IntegrityError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A student with email '{student.email}' already exists.",
        ) from exc


@app.get(
    "/students",
    response_model=list[StudentResponse],
    tags=["Students"],
)
def get_all_students(
    course: str | None = Query(
        default=None,
        description="Optional filter to list students in a specific course",
    ),
) -> list[dict]:
    """Retrieve all student records, optionally filtered by course."""
    return database.list_students(course=course)


@app.get(
    "/students/{student_id}",
    response_model=StudentResponse,
    tags=["Students"],
)
def get_student_by_id(student_id: int) -> dict:
    """Retrieve a single student record by ID."""
    student = database.get_student(student_id)
    if student is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student with ID {student_id} not found.",
        )
    return student


@app.put(
    "/students/{student_id}",
    response_model=StudentResponse,
    tags=["Students"],
)
def update_student(student_id: int, updates: StudentUpdate) -> dict:
    """Update a student's name, course, age, or email."""
    try:
        updated = database.update_student(student_id, updates)
    except sqlite3.IntegrityError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A student with email '{updates.email}' already exists.",
        ) from exc

    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student with ID {student_id} not found.",
        )
    return updated


@app.delete(
    "/students/{student_id}",
    response_model=DeleteResponse,
    tags=["Students"],
)
def delete_student(student_id: int) -> DeleteResponse:
    """Delete a student record by ID."""
    deleted = database.delete_student(student_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student with ID {student_id} not found.",
        )
    return DeleteResponse(
        message="Student deleted successfully",
        deleted_id=student_id,
    )


@app.post(
    "/ask",
    response_model=AskResponse,
    tags=["AI Assistant"],
)
async def ask_about_students(request: AskRequest) -> AskResponse:
    """Answer a natural language question using a local Ollama LLM and live student data."""
    students = database.list_students()
    student_context = json.dumps(students, indent=2)

    prompt = (
        "You are a helpful assistant for a Student Management System.\n"
        "Answer the user's question accurately using ONLY the student records provided below.\n"
        "If the answer cannot be determined from the records, say so clearly.\n\n"
        f"Total students: {len(students)}\n"
        f"Student records (JSON):\n{student_context}\n\n"
        f"Question: {request.query}\n"
        "Answer:"
    )

    ollama_url = os.getenv("OLLAMA_URL", OLLAMA_URL)
    payload = {
        "model": request.model,
        "prompt": prompt,
        "stream": False,
    }

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(ollama_url, json=payload)
            response.raise_for_status()
            data = response.json()
    except (httpx.ConnectError, httpx.ConnectTimeout) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                f"Could not connect to local Ollama instance at {ollama_url}. "
                "Make sure Ollama is installed and running (`ollama serve`) "
                f"and the model '{request.model}' is pulled (`ollama pull {request.model}`)."
            ),
        ) from exc
    except httpx.ReadTimeout as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="Local Ollama instance timed out while generating a response.",
        ) from exc
    except httpx.HTTPStatusError as exc:
        error_detail = exc.response.text
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Ollama returned HTTP {exc.response.status_code}: {error_detail}",
        ) from exc
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Error communicating with Ollama: {exc}",
        ) from exc

    answer = data.get("response", "").strip()
    if not answer:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Ollama returned an empty response.",
        )

    return AskResponse(
        query=request.query,
        model=request.model,
        answer=answer,
        student_count=len(students),
    )
