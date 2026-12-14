import os
import cv2
import numpy as np
from ultralytics import YOLO

# Lazy-loaded singleton model instance to avoid reloading weights on every request
_yolo_model = None

# Map COCO/YOLO detected classes to municipal grievance categories
CIVIC_CLASS_MAPPING = {
    "car": "Roads & Infrastructure",
    "truck": "Roads & Infrastructure",
    "bus": "Roads & Infrastructure",
    "motorcycle": "Roads & Infrastructure",
    "bicycle": "Roads & Infrastructure",
    "traffic light": "Electricity & Power",
    "fire hydrant": "Water Supply",
    "stop sign": "Roads & Infrastructure",
    "bench": "General Civic Issue",
    "bottle": "Sanitation & Waste",
    "cup": "Sanitation & Waste",
    "banana": "Sanitation & Waste",
    "apple": "Sanitation & Waste",
    "dog": "Sanitation & Waste",
    "cow": "General Civic Issue",
    "potted plant": "General Civic Issue"
}


def get_yolo_model():
    """Load YOLOv8 nano weights once and cache in memory."""
    global _yolo_model
    if _yolo_model is None:
        # Automatically downloads lightweight yolov8n.pt (~6 MB) on first run
        _yolo_model = YOLO("yolov8n.pt")
    return _yolo_model


def analyze_complaint_image(image_path: str) -> dict:
    """
    1. Reads image with OpenCV and checks image dimensions & blur/brightness validity.
    2. Runs YOLOv8 object detection to extract detected visual entities and confidence.
    3. Maps detections to suggested municipal departments.
    """
    if not os.path.exists(image_path):
        return {"status": "error", "message": "Image file not found on disk"}

    # Step 1: OpenCV Image Validation & Preprocessing
    img = cv2.imread(image_path)
    if img is None:
        return {"status": "error", "message": "Corrupted or unreadable image binary"}

    height, width, _ = img.shape
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    mean_brightness = float(np.mean(gray))
    laplacian_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())  # Sharpness/blur metric

    # Step 2: Run YOLOv8 Inference
    model = get_yolo_model()
    results = model.predict(source=img, conf=0.25, verbose=False)

    detections = []
    suggested_category = None
    top_confidence = 0.0

    for r in results:
        for box in r.boxes:
            cls_id = int(box.cls[0])
            label = model.names[cls_id]
            conf = round(float(box.conf[0]), 3)

            detections.append({
                "label": label,
                "confidence": conf
            })

            if conf > top_confidence:
                top_confidence = conf
                if label in CIVIC_CLASS_MAPPING:
                    suggested_category = CIVIC_CLASS_MAPPING[label]

    # Sort detections by confidence descending
    detections.sort(key=lambda x: x["confidence"], reverse=True)

    return {
        "status": "success",
        "image_metrics": {
            "resolution": f"{width}x{height}",
            "brightness": round(mean_brightness, 1),
            "sharpness_score": round(laplacian_var, 1),
            "is_valid_quality": mean_brightness > 15.0  # Flag completely black/unusable frames
        },
        "detections": detections[:5],  # Top 5 detected objects
        "primary_detected_object": detections[0]["label"] if detections else "unclassified_surface_issue",
        "top_confidence": top_confidence,
        "suggested_category": suggested_category
    }