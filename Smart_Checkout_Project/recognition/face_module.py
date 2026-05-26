import cv2 as cv
import numpy as np
import torch, pickle
from facenet_pytorch import InceptionResnetV1
from sklearn.preprocessing import LabelEncoder
import mediapipe as mp
from config import DEVICE, CONFIRM_THRESHOLD, EMBEDDINGS_PATH, SVM_PATH
from ui.draw import draw_box_with_corners, put_text


# تحميل النماذج والبيانات

if EMBEDDINGS_PATH is None or SVM_PATH is None:
    raise FileNotFoundError("ملفات face embeddings/SVM غير موجودة.")

facenet = InceptionResnetV1(pretrained='vggface2').eval().to(DEVICE)

data = np.load(EMBEDDINGS_PATH, allow_pickle=True)
labels_raw = data['arr_1']
encoder = LabelEncoder().fit(labels_raw)

with open(SVM_PATH, 'rb') as f:
    svm_model = pickle.load(f)

mp_face = mp.solutions.face_detection
face_detector = mp_face.FaceDetection(model_selection=0, min_detection_confidence=0.6)

def extract_embedding(face_rgb_160):
    t = torch.tensor(face_rgb_160, dtype=torch.float32).permute(2,0,1).unsqueeze(0)/255.0
    t = t.to(DEVICE)
    with torch.no_grad():
        emb = facenet(t).cpu().numpy()
    return emb

def predict_name_conf(emb):
    name, conf = "Unknown", 0.0
    if hasattr(svm_model, "predict_proba"):
        proba = svm_model.predict_proba(emb)
        conf = float(proba.max()*100.0)
        if conf >= 70.0:
            idx = int(np.argmax(proba))
            name = encoder.inverse_transform([idx])[0]
    return name, conf

def detect_and_recognize(frame_bgr):
    """يرجع: (boxes, best_name, best_conf, best_crop) وأيضًا يرسم على الإطار."""
    h, w, _ = frame_bgr.shape
    rgb = cv.cvtColor(frame_bgr, cv.COLOR_BGR2RGB)
    res = face_detector.process(rgb)
    best_name, best_conf, best_crop = None, 0.0, None
    boxes = []

    if res.detections:
        for det in res.detections:
            rb = det.location_data.relative_bounding_box
            x = max(int(rb.xmin*w), 0); y = max(int(rb.ymin*h), 0)
            ww = max(int(rb.width*w), 1); hh = max(int(rb.height*h), 1)
            x2, y2 = min(x+ww, w), min(y+hh, h)
            boxes.append((x,y,ww,hh))

            face_rgb = rgb[y:y2, x:x2]
            if face_rgb.size == 0 or face_rgb.shape[0] < 20 or face_rgb.shape[1] < 20:
                continue
            face_rgb_160 = cv.resize(face_rgb, (160,160), interpolation=cv.INTER_AREA)
            emb = extract_embedding(face_rgb_160)
            name, conf = predict_name_conf(emb)

            color = (0,255,0) if (conf >= CONFIRM_THRESHOLD and name != "Unknown") else (0,0,255)
            draw_box_with_corners(frame_bgr, x, y, ww, hh, color=color)
            put_text(frame_bgr, f"{name}: {conf:.1f}%", (x, max(20, y-8)), color=color)

            if conf > best_conf:
                best_conf, best_name = conf, name
                best_crop = frame_bgr[y:y2, x:x2].copy()

    return boxes, best_name, best_conf, best_crop
def face_present(frame_bgr) -> bool:
    """تحقّق خفيف لوجود وجه فقط (بدون Facenet/SVM)."""
    rgb = cv.cvtColor(frame_bgr, cv.COLOR_BGR2RGB)
    res = face_detector.process(rgb)
    return bool(res and res.detections)
