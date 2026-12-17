# AI Smart Vision Assistant Backend

FastAPI backend for object detection, OCR, Indian currency detection, enrolled-face recognition, Gemini scene understanding, obstacle awareness, and navigation guidance.

## Requirements

- Windows 11
- Python 3.11 (recommended)
- Firebase project and service account
- Gemini API key
- YOLO currency model for real currency inference

## Windows setup

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Configure `.env`, place Firebase `serviceAccountKey.json` in the project root or set `FIREBASE_CREDENTIALS_PATH`, and place AI weights under `trained_models/`.

Start:

```powershell
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs`.

## Firebase

1. Create a Firebase project.
2. Enable Email/Password authentication.
3. Create a Web App and copy its Web API Key to `FIREBASE_API_KEY`.
4. Create a service account key in Project Settings > Service Accounts.
5. Download it as `serviceAccountKey.json` or set `FIREBASE_CREDENTIALS_PATH`.
6. Enable Firestore Native mode.

Private endpoints require `Authorization: Bearer <Firebase ID token>`.

## Models

- Object detection: set `OBJECT_MODEL_PATH` to a YOLO `.pt` file. If unavailable, the ultralytics package may download `yolov8n.pt` for COCO detection.
- Currency: the custom YOLO model is loaded from `trained_models/currency_detection/best.pt`. It supports INR labels for 10, 20, 50, 100, 200, 500, and 2000 rupee notes. Model weights are excluded from source control and must be supplied separately when deploying.
- OCR: EasyOCR downloads model files on first use.
- Face recognition: this implementation uses OpenCV YuNet/SFace models only for explicitly enrolled contacts.
- Gemini: set `GOOGLE_GEMINI_API_KEY`.

## Detection history

Successful object, currency, face-recognition, text-reading, scene, obstacle, and navigation results are saved under `users/{uid}/detection_history` in Firestore. Responses include a `history_id`; `GET /api/history` returns the newest records first, and `DELETE /api/history/{history_id}` removes an owned record. Uploaded images are never saved in history. Firestore must be configured for these endpoints and history retrieval to succeed.

## Tests

```powershell
pytest -q
```

The tests verify health and request safety. Real model inference must be validated with user-owned or appropriately licensed sample images and, for face recognition, explicit participant consent.

## Safety

Obstacle and navigation outputs are guidance only. The backend does not claim autonomous navigation reliability or counterfeit-currency detection. Do not store camera images permanently; the API processes uploads temporarily and face embeddings are stored only in Firestore profiles.
