ExamGuard AI
=============

ExamGuard AI is a FastAPI and browser-based online assessment demo with candidate registration/login,
single-face camera verification, 18 Python multiple-choice questions, 2 Python coding challenges with
test-case feedback, scoring, result emails, and an admin attempt view.

The coding questions ask for `sum_even_numbers(numbers)` and
`is_palindrome(text)`. Their test cases run in a restricted Python interpreter; imports and
arbitrary Python APIs are intentionally unavailable.

Requirements
------------

- Python 3.10
- A modern browser
- A camera for single-face verification
- SMTP credentials to email exam results

Setup
-----

```powershell
cd C:\Users\91939\OneDrive\Desktop\projects\ExamGuard_AI
.\venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

Run
---

Start the API and static frontend:

```powershell
.\venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

Open:

- Candidate portal: http://127.0.0.1:8000/
- API documentation: http://127.0.0.1:8000/docs
- Frontend paths: http://127.0.0.1:8000/frontend/login.html
- Admin dashboard: http://127.0.0.1:8000/frontend/admin.html

Camera access requires localhost or HTTPS. Data is stored in `examguard.db`.

Result email configuration
--------------------------

For Gmail, enable 2-Step Verification and create an App Password. Run the helper from the project
folder; it prompts for the Gmail address and App Password locally, keeps them only in the server
process environment, and does not save them to a file:

```powershell
.\start_examguard_gmail.ps1
```

Keep that PowerShell window open while using the app. Alternatively, set SMTP settings manually
in the same PowerShell window before starting the server. Do not use your normal Gmail password:

```powershell
$env:SMTP_HOST = "smtp.gmail.com"
$env:SMTP_PORT = "587"
$env:SMTP_USERNAME = "your-address@gmail.com"
$env:SMTP_PASSWORD = "your-google-app-password"
$env:SMTP_FROM_EMAIL = "your-address@gmail.com"
$env:SMTP_USE_SSL = "false"
.\venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

Port 587 uses STARTTLS. For an SSL SMTP server on port 465, set `SMTP_PORT` to `465` and
`SMTP_USE_SSL` to `true`. If SMTP is not configured or delivery fails, the exam result is still
saved, and the result page reports that the email was not sent.