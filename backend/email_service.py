import os
import smtplib
import ssl
from email.message import EmailMessage


def send_exam_result_email(
    recipient: str,
    candidate_name: str,
    score: int,
    total_questions: int,
    percentage: float,
    passed: bool,
    violations: int,
) -> tuple[bool, str]:
    host = os.getenv("SMTP_HOST")
    username = os.getenv("SMTP_USERNAME")
    password = os.getenv("SMTP_PASSWORD")
    sender = os.getenv("SMTP_FROM_EMAIL") or username
    if not all((host, username, password, sender)):
        return False, "Email service is not configured."

    port = int(os.getenv("SMTP_PORT", "587"))
    use_ssl = os.getenv("SMTP_USE_SSL", "false").lower() == "true"
    message = EmailMessage()
    message["Subject"] = "Your ExamGuard AI exam result"
    message["From"] = sender
    message["To"] = recipient
    message.set_content(
        f"""Hello {candidate_name},

Your ExamGuard AI examination is complete.

Score: {score} / {total_questions}
Percentage: {percentage:.2f}%
Result: {"Passed" if passed else "Not passed"}
Proctor warnings: {violations}

Regards,
ExamGuard AI
"""
    )

    context = ssl.create_default_context()
    if use_ssl:
        with smtplib.SMTP_SSL(host, port, timeout=15, context=context) as server:
            server.login(username, password)
            server.send_message(message)
    else:
        with smtplib.SMTP(host, port, timeout=15) as server:
            server.ehlo()
            server.starttls(context=context)
            server.ehlo()
            server.login(username, password)
            server.send_message(message)

    return True, "Result email sent."
