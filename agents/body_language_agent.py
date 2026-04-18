"""
Body Language Agent
--------------------
Analyses candidate video using MediaPipe (Google, free, runs locally).

Detects:
  1. Eye Contact       — is the candidate looking at the camera?
  2. Posture           — sitting straight or slouching?
  3. Hand Gestures     — natural gestures vs fidgeting?
  4. Facial Expression — confident, neutral, or nervous?

No API key needed. No internet needed. Runs on your CPU.

Install:
    pip install mediapipe opencv-python
"""

import cv2
import numpy as np
import os
from pathlib import Path

SAMPLE_FRAMES = 30


def analyse_body_language(video_path: str) -> dict:
    try:
        import mediapipe as mp
    except ImportError:
        return {
            "error": "MediaPipe not installed. Run: pip install mediapipe opencv-python",
            "overall_score": 0,
        }

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return {"error": "Could not open video file.", "overall_score": 0}

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    duration = round(total_frames / fps, 1)

    if total_frames == 0:
        cap.release()
        return {"error": "Video appears to be empty.", "overall_score": 0}

    frame_indices = np.linspace(0, total_frames - 1, SAMPLE_FRAMES, dtype=int)
    frames = []
    for idx in frame_indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(idx))
        ret, frame = cap.read()
        if ret:
            frames.append(frame)
    cap.release()

    if not frames:
        return {"error": "Could not read frames from video.", "overall_score": 0}

    eye_result     = _analyse_eye_contact(frames, mp)
    posture_result = _analyse_posture(frames, mp)
    gesture_result = _analyse_gestures(frames, mp)
    face_result    = _analyse_facial_expression(frames, mp)

    overall = round(
        eye_result["score"]     * 0.30 +
        posture_result["score"] * 0.25 +
        gesture_result["score"] * 0.20 +
        face_result["score"]    * 0.25,
        1
    )

    if overall >= 75:
        verdict = "Confident & Engaged"
        verdict_color = "green"
    elif overall >= 55:
        verdict = "Adequate Presence"
        verdict_color = "orange"
    else:
        verdict = "Needs Improvement"
        verdict_color = "red"

    return {
        "overall_score":     overall,
        "verdict":           verdict,
        "verdict_color":     verdict_color,
        "duration_sec":      duration,
        "frames_analysed":   len(frames),
        "eye_contact":       eye_result,
        "posture":           posture_result,
        "gestures":          gesture_result,
        "facial_expression": face_result,
    }


def _analyse_eye_contact(frames, mp):
    mp_face_mesh = mp.solutions.face_mesh
    looking_count = 0
    face_detected = 0

    with mp_face_mesh.FaceMesh(
        static_image_mode=True,
        max_num_faces=1,
        refine_landmarks=True,
        min_detection_confidence=0.5
    ) as face_mesh:
        for frame in frames:
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            result = face_mesh.process(rgb)
            if not result.multi_face_landmarks:
                continue
            face_detected += 1
            lm = result.multi_face_landmarks[0].landmark
            try:
                left_iris_x  = lm[468].x
                left_eye_l   = lm[33].x
                left_eye_r   = lm[133].x
                left_centre  = (left_eye_l + left_eye_r) / 2
                left_ratio   = abs(left_iris_x - left_centre) / (abs(left_eye_r - left_eye_l) + 1e-6)

                right_iris_x = lm[473].x
                right_eye_l  = lm[362].x
                right_eye_r  = lm[263].x
                right_centre = (right_eye_l + right_eye_r) / 2
                right_ratio  = abs(right_iris_x - right_centre) / (abs(right_eye_r - right_eye_l) + 1e-6)

                if left_ratio < 0.25 and right_ratio < 0.25:
                    looking_count += 1
            except (IndexError, AttributeError):
                continue

    if face_detected == 0:
        return {"score": 50, "label": "Face Not Detected", "detail": "Ensure good lighting and face is visible.", "percentage": 0}

    pct = round((looking_count / face_detected) * 100)
    score = min(100, pct)

    if pct >= 70:
        label  = "Strong Eye Contact ✅"
        detail = f"Looking at camera {pct}% of the time — confident and engaged."
    elif pct >= 40:
        label  = "Moderate Eye Contact ⚠️"
        detail = f"Looking at camera {pct}% of the time — could be more consistent."
    else:
        label  = "Poor Eye Contact ❌"
        detail = f"Looking at camera only {pct}% of the time — appears distracted or nervous."

    return {"score": score, "label": label, "detail": detail, "percentage": pct}


def _analyse_posture(frames, mp):
    mp_pose = mp.solutions.pose
    good_count = 0
    pose_detected = 0

    with mp_pose.Pose(static_image_mode=True, min_detection_confidence=0.5) as pose:
        for frame in frames:
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            result = pose.process(rgb)
            if not result.pose_landmarks:
                continue
            pose_detected += 1
            lm = result.pose_landmarks.landmark
            try:
                nose           = lm[0]
                left_shoulder  = lm[11]
                right_shoulder = lm[12]
                left_hip       = lm[23]
                right_hip      = lm[24]

                shoulder_tilt   = abs(left_shoulder.y - right_shoulder.y)
                shoulders_level = shoulder_tilt < 0.05
                avg_shoulder_y  = (left_shoulder.y + right_shoulder.y) / 2
                is_upright      = nose.y < avg_shoulder_y
                avg_hip_y       = (left_hip.y + right_hip.y) / 2
                not_hunched     = left_shoulder.y < avg_hip_y

                if shoulders_level and is_upright and not_hunched:
                    good_count += 1
            except (IndexError, AttributeError):
                continue

    if pose_detected == 0:
        return {"score": 50, "label": "Pose Not Detected", "detail": "Ensure upper body is visible in frame.", "percentage": 0}

    pct = round((good_count / pose_detected) * 100)
    score = min(100, pct)

    if pct >= 70:
        label  = "Good Posture ✅"
        detail = f"Sitting straight and upright {pct}% of the time — professional appearance."
    elif pct >= 40:
        label  = "Average Posture ⚠️"
        detail = f"Good posture {pct}% of the time — some slouching detected."
    else:
        label  = "Poor Posture ❌"
        detail = f"Slouching detected in majority of frames — may appear unprofessional."

    return {"score": score, "label": label, "detail": detail, "percentage": pct}


def _analyse_gestures(frames, mp):
    mp_hands = mp.solutions.hands
    wrist_positions = []
    hands_detected_frames = 0

    with mp_hands.Hands(static_image_mode=True, max_num_hands=2, min_detection_confidence=0.5) as hands:
        for frame in frames:
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            result = hands.process(rgb)
            if result.multi_hand_landmarks:
                hands_detected_frames += 1
                wrist = result.multi_hand_landmarks[0].landmark[0]
                wrist_positions.append((wrist.x, wrist.y))
            else:
                wrist_positions.append(None)

    if hands_detected_frames < 3:
        return {"score": 70, "label": "Hands Still / Off-Screen 👍", "detail": "Candidate appears composed and still.", "movement": "minimal"}

    movements = []
    prev = None
    for pos in wrist_positions:
        if pos and prev:
            dist = ((pos[0]-prev[0])**2 + (pos[1]-prev[1])**2) ** 0.5
            movements.append(dist)
        if pos:
            prev = pos

    if not movements:
        return {"score": 70, "label": "Unable to track", "detail": "", "movement": "unknown"}

    avg_movement = np.mean(movements)

    if avg_movement < 0.01:
        return {"score": 85, "label": "Calm & Composed ✅", "detail": "Minimal hand movement — appears calm.", "movement": "minimal"}
    elif avg_movement < 0.04:
        return {"score": 90, "label": "Natural Gestures ✅", "detail": "Natural hand gestures — enhances communication.", "movement": "natural"}
    elif avg_movement < 0.08:
        return {"score": 60, "label": "Some Fidgeting ⚠️", "detail": "Moderate hand movement — slight nervousness.", "movement": "moderate"}
    else:
        return {"score": 35, "label": "Heavy Fidgeting ❌", "detail": "Excessive hand movement — high nervousness.", "movement": "heavy"}


def _analyse_facial_expression(frames, mp):
    mp_face_mesh = mp.solutions.face_mesh
    expression_scores = []
    face_detected = 0

    with mp_face_mesh.FaceMesh(
        static_image_mode=True,
        max_num_faces=1,
        refine_landmarks=True,
        min_detection_confidence=0.5
    ) as face_mesh:
        for frame in frames:
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            result = face_mesh.process(rgb)
            if not result.multi_face_landmarks:
                continue
            face_detected += 1
            lm = result.multi_face_landmarks[0].landmark
            try:
                mouth_left   = lm[61]
                mouth_right  = lm[291]
                mouth_top    = lm[13]
                mouth_bottom = lm[14]
                mouth_centre_y = (mouth_top.y + mouth_bottom.y) / 2
                corners_avg_y  = (mouth_left.y + mouth_right.y) / 2
                smile_score    = mouth_centre_y - corners_avg_y

                left_eye_open  = abs(lm[159].y - lm[145].y)
                right_eye_open = abs(lm[386].y - lm[374].y)
                avg_eye_open   = (left_eye_open + right_eye_open) / 2

                left_brow_raise  = lm[159].y - lm[70].y
                right_brow_raise = lm[386].y - lm[300].y
                avg_brow_raise   = (left_brow_raise + right_brow_raise) / 2

                frame_score = 50
                if smile_score > 0.01:
                    frame_score += 20
                elif smile_score < -0.005:
                    frame_score -= 10
                if avg_eye_open > 0.025:
                    frame_score += 15
                elif avg_eye_open < 0.015:
                    frame_score -= 15
                if avg_brow_raise > 0.03:
                    frame_score += 10

                expression_scores.append(max(0, min(100, frame_score)))
            except (IndexError, AttributeError):
                continue

    if face_detected == 0 or not expression_scores:
        return {"score": 50, "label": "Face Not Detected", "detail": "Ensure face is well lit.", "expression": "unknown"}

    avg_score = round(np.mean(expression_scores))

    if avg_score >= 72:
        return {"score": avg_score, "label": "Confident & Positive 😊", "detail": "Confident expression — smiling, alert, engaged.", "expression": "confident"}
    elif avg_score >= 50:
        return {"score": avg_score, "label": "Neutral & Composed 😐", "detail": "Professional neutral expression throughout.", "expression": "neutral"}
    else:
        return {"score": avg_score, "label": "Appears Nervous / Tense 😟", "detail": "Expression suggests nervousness — tight mouth, reduced smiling.", "expression": "nervous"}


def format_body_language_report(result: dict, candidate_name: str) -> dict:
    if "error" in result:
        return {"error": result["error"]}

    overall = result["overall_score"]
    expr    = result["facial_expression"]["expression"]
    move    = result["gestures"].get("movement", "unknown")
    eye     = result["eye_contact"]["percentage"]

    parts = []
    if eye >= 70:
        parts.append("maintains strong eye contact")
    elif eye >= 40:
        parts.append("has moderate eye contact")
    else:
        parts.append("struggles with eye contact")

    if expr == "confident":
        parts.append("appears confident and positive")
    elif expr == "neutral":
        parts.append("maintains a professional neutral expression")
    else:
        parts.append("shows signs of nervousness")

    if move in ["minimal", "natural"]:
        parts.append("and uses calm, controlled gestures")
    elif move == "moderate":
        parts.append("and shows some nervous hand movement")
    else:
        parts.append("and fidgets heavily")

    summary = f"{candidate_name} " + ", ".join(parts) + "."

    return {
        "candidate":      candidate_name,
        "overall_score":  overall,
        "verdict":        result["verdict"],
        "summary":        summary,
        "breakdown": {
            "Eye Contact":       result["eye_contact"],
            "Posture":           result["posture"],
            "Hand Gestures":     result["gestures"],
            "Facial Expression": result["facial_expression"],
        },
        "duration_sec":    result.get("duration_sec"),
        "frames_analysed": result.get("frames_analysed"),
    }