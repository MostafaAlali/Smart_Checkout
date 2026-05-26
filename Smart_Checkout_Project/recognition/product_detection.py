import os
import cv2 as cv
import numpy as np
from collections import defaultdict
from ultralytics import YOLO
from config import YOLO_WEIGHTS, PROD_COUNT_CONF, DEVICE, POSITION_DIST_THR_FRAC, IOU_MERGE_THR, POSITION_DIST_THR_FRAC ,IOU_MERGE_THR
from ui.draw import put_text
import random
import math

_yolo = None
_names = None
_class_colors = {}

def get_yolo():
    global _yolo, _names
    if _yolo is None:
        if not os.path.exists(YOLO_WEIGHTS):
            raise FileNotFoundError(f"YOLO weights not found: {YOLO_WEIGHTS}")
        _yolo = YOLO(YOLO_WEIGHTS)
        _yolo.to(DEVICE)
        names = _yolo.names
        _names = names if isinstance(names, dict) else {i: n for i,n in enumerate(names)}
        print("🧠 YOLO ready on", DEVICE)
    return _yolo, _names

def get_color_for_class(cid):
    if cid not in _class_colors:
        _class_colors[cid] = (
            random.randint(50, 255),
            random.randint(50, 255),
            random.randint(50, 255)
        )
    return _class_colors[cid]

def iou_xyxy(a, b):
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0, ix2 - ix1), max(0, iy2 - iy1)
    inter = iw * ih
    if inter == 0:
        return 0.0
    a_area = max(0, ax2 - ax1) * max(0, ay2 - ay1)
    b_area = max(0, bx2 - bx1) * max(0, by2 - by1)
    union = a_area + b_area - inter
    return inter / union if union > 0 else 0.0

def center_of(box):
    x1, y1, x2, y2 = box
    return ( (x1 + x2) * 0.5, (y1 + y2) * 0.5 )

def detect_and_draw(frame_bgr, session_max_counts: defaultdict, session_item_positions: defaultdict, session_item_conf: defaultdict):
    
    """
    يرسم الصناديق ويحدّث:
      - session_item_positions: لكل صنف لائحة صناديق "مرتكزات" تمثل قطعًا فريدة مكانياً.
      - session_max_counts[cid] = len(session_item_positions[cid])
    المنطق:
      - كل كشف > PROD_COUNT_CONF:
         * إذا IoU مع أي مرتكز موجود >= IOU_MERGE_THR → نفس القطعة (لا زيادة).
         * وإلا إذا المسافة بين المراكز > threshold من قطر الصورة بالنسبة لكل المرتكزات → قطعة جديدة (أضف مرتكز).
    """
    yolo, names = get_yolo()
    h, w = frame_bgr.shape[:2]
    diag = math.hypot(w, h)
    dist_thr = POSITION_DIST_THR_FRAC * diag

    results = yolo.predict(source=frame_bgr, imgsz=640, conf=0.5, iou=0.5, verbose=False)
    if not results:
        return

    r0 = results[0]
    boxes = r0.boxes
    if boxes is None or boxes.xyxy is None or len(boxes) == 0:
        return

    xyxy = boxes.xyxy.cpu().numpy().astype(int)
    confs = boxes.conf.cpu().numpy()
    clses = boxes.cls.cpu().numpy().astype(int)

    for (x1, y1, x2, y2), c, k in zip(xyxy, confs, clses):
        if c < PROD_COUNT_CONF:
            continue

        # رسم أنحف + شريط خلفية للنص
        color = get_color_for_class(k)
        label = f"{names.get(k, str(k))} {c:.2f}" if names else f"{k} {c:.2f}"

        # خلفية للنص
        (tw, th), _ = cv.getTextSize(label, cv.FONT_HERSHEY_SIMPLEX, 0.6, 2)
        y_text = max(20, y1 - 5)
        cv.rectangle(frame_bgr, (x1, y_text - th - 4), (x1 + tw + 2, y_text + 2), color, -1)
        cv.putText(frame_bgr, label, (x1 + 1, y_text - 2), cv.FONT_HERSHEY_SIMPLEX, 0.6, (255,255,255), 2)

        # إطار ملون رفيع
        cv.rectangle(frame_bgr, (x1, y1), (x2, y2), color, 2)

        # ======= منطق التجميع المكاني =======
        cur_box = (x1, y1, x2, y2)
        cur_cx, cur_cy = center_of(cur_box)
        anchors = session_item_positions[k]  # قائمة صناديق سابقة لهذا الصنف

        is_new_item = True
        for anc in anchors:
            # إذا IoU عالي أو المسافة قريبة → نفس القطعة
            if iou_xyxy(cur_box, anc) >= IOU_MERGE_THR:
                is_new_item = False
                break
            ax1, ay1, ax2, ay2 = anc
            acx, acy = center_of(anc)
            dist = math.hypot(cur_cx - acx, cur_cy - acy)
            if dist <= dist_thr:
                is_new_item = False
                break

        if is_new_item:
            anchors.append(cur_box)  # أضف مرتكزًا جديدًا (قطعة جديدة)
            # تخزين أعلى قيمة confidence لكل صنف
        session_item_conf[k] = max(session_item_conf[k], float(c))

    # حدّث عدّاد الجلسة: عدد القطع الفريدة لكل صنف
    for cid, anchors in session_item_positions.items():
        session_max_counts[cid] = max(session_max_counts[cid], len(anchors))
