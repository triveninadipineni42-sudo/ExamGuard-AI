
from pydantic import BaseModel, Field
from typing import Optional


class CandidateRegister(BaseModel):
    name: str
    email: str
    password: str


class CandidateLogin(BaseModel):
    email: str
    password: str


class ExamSubmission(BaseModel):
    candidate_id: int
    score: int
    total_questions: int
    violations: int = 0


class CodeRunRequest(BaseModel):
    challenge_id: str
    source: str = Field(max_length=8000)


class CandidateResponse(BaseModel):
    id: int
    name: str
    email: str
    status: str = "registered"
