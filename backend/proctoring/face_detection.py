
import cv2
import mediapipe as mp


class FaceDetector:

    def __init__(self):
        self.mp_face_detection = mp.solutions.face_detection

        self.detector = self.mp_face_detection.FaceDetection(
            model_selection=0,
            min_detection_confidence=0.6
        )

    def detect_faces(self, image):
        """
        Input: OpenCV image
        Output: Number of faces detected
        """

        rgb_image = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2RGB
        )

        results = self.detector.process(rgb_image)

        if results.detections:
            return len(results.detections)

        return 0

    def close(self):
        self.detector.close()


# Create detector object
face_detector = FaceDetector()
