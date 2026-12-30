
from fastapi import APIRouter, HTTPException
from backend.models import CandidateRegister, CandidateLogin
from backend.database import get_database
import hashlib
import secrets

router = APIRouter(prefix="/auth", tags=["Authentication"])


def hash_password(password: str, salt: str = None):
    if salt is None:
        salt = secrets.token_hex(16)

    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        310000
    ).hex()

    return f"{salt}${hashed}"


def verify_password(password: str, stored_password: str):
    salt, original_hash = stored_password.split("$")

    new_hash = hash_password(password, salt).split("$")[1]

    return secrets.compare_digest(new_hash, original_hash)


@router.post("/register")
def register_candidate(candidate: CandidateRegister):

    connection = get_database()
    cursor = connection.cursor()

    try:
        password_hash = hash_password(candidate.password)

        cursor.execute(
            """
            INSERT INTO candidates (name, email, password)
            VALUES (?, ?, ?)
            """,
            (candidate.name, candidate.email, password_hash)
        )

        connection.commit()

        return {
            "message": "Candidate registered successfully",
            "candidate_id": cursor.lastrowid
        }

    except Exception as error:
        if "UNIQUE constraint failed" in str(error):
            raise HTTPException(
                status_code=409,
                detail="Email already registered"
            )
        raise HTTPException(status_code=500, detail="Registration failed")

    finally:
        connection.close()


@router.post("/login")
def login_candidate(candidate: CandidateLogin):

    connection = get_database()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT * FROM candidates WHERE email = ?",
            (candidate.email,)
        )

        user = cursor.fetchone()

        if user is None:
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )

        if not verify_password(candidate.password, user["password"]):
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )

        return {
            "message": "Login successful",
            "candidate_id": user["id"],
            "name": user["name"],
            "email": user["email"]
        }

    finally:
        connection.close()
