"""Pydantic schemas for request validation and Swagger UI documentation."""

import re

from pydantic import BaseModel, ConfigDict, Field, field_validator

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate_email(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip().lower()
    if not EMAIL_REGEX.match(cleaned):
        raise ValueError("Invalid email address format")
    return cleaned


class StudentBase(BaseModel):
    """Shared student attributes."""

    name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Full name of the student",
        examples=["Aarav Sharma"],
    )
    course: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Course or class the student is enrolled in",
        examples=["Python Backend"],
    )
    age: int = Field(
        ...,
        ge=5,
        le=120,
        description="Age of the student in years",
        examples=[21],
    )
    email: str = Field(
        ...,
        description="Unique email address of the student",
        examples=["aarav.sharma@example.com"],
    )

    @field_validator("email")
    @classmethod
    def check_email(cls, value: str) -> str:
        return _validate_email(value)  # type: ignore[return-value]


class StudentCreate(StudentBase):
    """Payload for creating a new student record."""


class StudentUpdate(BaseModel):
    """Payload for updating an existing student record. All fields are optional."""

    name: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
        description="Updated full name",
        examples=["Aarav Sharma"],
    )
    course: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
        description="Updated course or class",
        examples=["FastAPI & DevOps"],
    )
    age: int | None = Field(
        default=None,
        ge=5,
        le=120,
        description="Updated age in years",
        examples=[22],
    )
    email: str | None = Field(
        default=None,
        description="Updated unique email address",
        examples=["aarav.updated@example.com"],
    )

    @field_validator("email")
    @classmethod
    def check_email(cls, value: str | None) -> str | None:
        return _validate_email(value)


class StudentResponse(StudentBase):
    """Student record returned by API responses."""

    id: int = Field(..., description="Unique auto-generated student ID", examples=[1])

    model_config = ConfigDict(from_attributes=True)


class DeleteResponse(BaseModel):
    """Confirmation payload returned after deleting a student."""

    message: str = Field(..., examples=["Student deleted successfully"])
    deleted_id: int = Field(..., examples=[1])


class AskRequest(BaseModel):
    """Natural language query payload for the local Ollama AI assistant."""

    query: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="Natural language question about the enrolled students",
        examples=["How many students are enrolled in the Python Backend course?"],
    )
    model: str = Field(
        default="llama3",
        min_length=1,
        max_length=100,
        description="Local Ollama model name to query (e.g., llama3, mistral)",
        examples=["llama3"],
    )


class AskResponse(BaseModel):
    """AI-generated answer grounded in current student records."""

    query: str
    model: str
    answer: str
    student_count: int
