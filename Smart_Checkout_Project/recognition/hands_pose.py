import mediapipe as mp
import cv2 as cv
from ui.draw import put_text

mp_hands = mp.solutions.hands
mp_pose  = mp.solutions.pose
mp_draw  = mp.solutions.drawing_utils

hands_detector = mp_hands.Hands(static_image_mode=False, max_num_hands=2, min_detection_confidence=0.7)
pose_detector  = mp_pose.Pose(static_image_mode=False, model_complexity=1,
                              enable_segmentation=False, min_detection_confidence=0.6,
                              min_tracking_confidence=0.6)

POSE_VIS_THR = 0.6

def draw_hands(frame_bgr, hands_res):
    hands = hands_res.multi_hand_landmarks if hands_res and hands_res.multi_hand_landmarks else []
    for hl in hands:
        mp_draw.draw_landmarks(frame_bgr, hl, mp_hands.HAND_CONNECTIONS)
    return hands

def both_forearms_visible(pose_res, vis_thr=POSE_VIS_THR):
    if pose_res is None or pose_res.pose_landmarks is None:
        return False
    lm = pose_res.pose_landmarks.landmark
    def ok(idx):
        v = lm[idx].visibility
        return v >= vis_thr
    return ok(13) and ok(14)  # المرفقان

def hands_or_forearms_ok(rgb):
    """يرجع (both_ok, hands_count, pose_res) ويقوم برسم اليدين."""
    hands_res = hands_detector.process(rgb)
    hands = hands_res.multi_hand_landmarks if hands_res and hands_res.multi_hand_landmarks else []
    pose_res = pose_detector.process(rgb)
    both_ok = (len(hands) >= 2) or both_forearms_visible(pose_res)
    return both_ok, len(hands), pose_res, hands_res
