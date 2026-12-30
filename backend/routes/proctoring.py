
from fastapi import APIRouter, UploadFile, File, HTTPException
import cv2
import numpy as np

from backend.proctoring.face_detection import face_detector

router = APIRouter(prefix="/proctoring", tags=["Proctoring"])


@router.post("/detect-face")
async def detect_face(file: UploadFile = File(...)):

    if file.content_type not in ["image/jpeg", "image/png"]:
        raise HTTPException(
            status_code=400,
            detail="Please upload a JPG or PNG image"
        )

    image_bytes = await file.read()

    if not image_bytes:
        raise HTTPException(
            status_code=400,
            detail="Uploaded image is empty"
        )

    image_array = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

    if image is None:
        raise HTTPException(
            status_code=400,
            detail="Invalid image"
        )

    face_count = face_detector.detect_faces(image)

    if face_count == 0:
        status = "No face detected"
    elif face_count == 1:
        status = "One face detected"
    else:
        status = "Multiple faces detected"

    return {
        "face_count": face_count,
        "status": status
    }
