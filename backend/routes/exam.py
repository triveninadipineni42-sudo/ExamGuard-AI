import logging
import smtplib

from fastapi import APIRouter, HTTPException

from backend.code_runner import run_challenge
from backend.database import get_database
from backend.email_service import send_exam_result_email
from backend.models import CodeRunRequest, ExamSubmission


router = APIRouter(prefix="/exam", tags=["Examination"])
logger = logging.getLogger(__name__)


@router.post("/run-code")
def run_code(request: CodeRunRequest):
    try:
        return run_challenge(request.challenge_id, request.source)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.post("/submit")
def submit_exam(submission: ExamSubmission):
    if submission.total_questions <= 0:
        raise HTTPException(status_code=400, detail="Total questions must be greater than zero")
    if submission.score < 0 or submission.score > submission.total_questions:
        raise HTTPException(status_code=400, detail="Invalid exam score")

    connection = get_database()
    cursor = connection.cursor()
    try:
        candidate = cursor.execute(
            "SELECT id, name, email FROM candidates WHERE id = ?",
            (submission.candidate_id,),
        ).fetchone()
        if candidate is None:
            raise HTTPException(status_code=404, detail="Candidate not found")

        percentage = round((submission.score / submission.total_questions) * 100, 2)
        cursor.execute(
            """
            INSERT INTO exam_attempts
                (candidate_id, score, total_questions, percentage, violations)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                submission.candidate_id,
                submission.score,
                submission.total_questions,
                percentage,
                max(0, submission.violations),
            ),
        )
        connection.commit()
        attempt_id = cursor.lastrowid
        violations = max(0, submission.violations)
        passed = percentage >= 50
        try:
            email_sent, email_message = send_exam_result_email(
                recipient=candidate["email"],
                candidate_name=candidate["name"],
                score=submission.score,
                total_questions=submission.total_questions,
                percentage=percentage,
                passed=passed,
                violations=violations,
            )
        except (OSError, smtplib.SMTPException, ValueError):
            logger.exception(
                "Could not send exam result email to %s",
                candidate["email"],
            )
            email_sent = False
            email_message = "Result email could not be sent. Check SMTP settings and server logs."

        return {
            "message": "Exam submitted successfully",
            "attempt_id": attempt_id,
            "score": submission.score,
            "total_questions": submission.total_questions,
            "percentage": percentage,
            "passed": passed,
            "violations": violations,
            "email": candidate["email"],
            "email_sent": email_sent,
            "email_message": email_message,
        }
    finally:
        connection.close()


@router.get("/attempts")
def list_attempts():
    connection = get_database()
    cursor = connection.cursor()
    try:
        rows = cursor.execute(
            """
            SELECT a.id, a.candidate_id, c.name, c.email,
                   a.score, a.total_questions, a.percentage, a.violations, a.submitted_at
            FROM exam_attempts a
            JOIN candidates c ON c.id = a.candidate_id
            ORDER BY a.submitted_at DESC, a.id DESC
            """
        ).fetchall()
        return {"attempts": [dict(row) for row in rows]}
    finally:
        connection.close()
