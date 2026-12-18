"""GestureGroove dataset collector.

Shows the webcam feed with detected hand landmarks. Pick a gesture with the
number keys, then press SPACE to save the current hand's 21 landmarks
(x, y, z) plus the label as one row in data/gestures.csv.
"""

import csv
import os
import sys

import cv2
import mediapipe as mp

# ---------- Paths ----------
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(PROJECT_DIR, "data")
CSV_FILE = os.path.join(DATA_DIR, "gestures.csv")

# ---------- Settings ----------
NUM_LANDMARKS = 21
WINDOW_NAME = "GestureGroove Dataset Collector"

GESTURE_KEYS = {
    ord("1"): "open_palm",
    ord("2"): "thumbs_up",
    ord("3"): "peace",
    ord("4"): "fist",
    ord("5"): "none",
}

# ---------- MediaPipe ----------
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils


def build_headers():
    """Column names: x0, y0, z0, ... x20, y20, z20, label."""
    headers = []
    for i in range(NUM_LANDMARKS):
        headers += [f"x{i}", f"y{i}", f"z{i}"]
    headers.append("label")
    return headers


def ensure_csv_exists():
    """Create the data folder and write the header row if the CSV is empty."""
    os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(CSV_FILE) or os.path.getsize(CSV_FILE) == 0:
        with open(CSV_FILE, mode="w", newline="") as file:
            csv.writer(file).writerow(build_headers())


def landmarks_to_row(hand_landmarks):
    """Flatten 21 landmarks into [x0, y0, z0, x1, y1, z1, ...]."""
    row = []
    for landmark in hand_landmarks.landmark:
        row += [landmark.x, landmark.y, landmark.z]
    return row


def save_sample(row, label):
    with open(CSV_FILE, mode="a", newline="") as file:
        csv.writer(file).writerow(row + [label])


def draw_overlay(frame, current_label):
    """Draw the selected gesture and the key instructions on the frame."""
    font = cv2.FONT_HERSHEY_SIMPLEX

    cv2.putText(
        frame, f"Gesture: {current_label}", (10, 30),
        font, 0.7, (0, 255, 0), 2
    )

    cv2.putText(
        frame, "1: Open Palm  2: Thumbs Up  3: Peace", (10, 65),
        font, 0.5, (255, 255, 255), 1
    )

    cv2.putText(
        frame, "4: Fist  5: None  SPACE: Capture  Q: Quit", (10, 95),
        font, 0.5, (255, 255, 255), 1
    )


def main():
    ensure_csv_exists()

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Could not open webcam!")
        sys.exit(1)

    print("Webcam started!")
    print("Press 1: Open Palm")
    print("Press 2: Thumbs Up")
    print("Press 3: Peace")
    print("Press 4: Fist")
    print("Press 5: None")
    print("Press SPACE: Capture sample")
    print("Press Q: Quit")

    current_label = None

    with mp_hands.Hands(
        max_num_hands=1,
        min_detection_confidence=0.7,
        min_tracking_confidence=0.7,
    ) as hands:
        while True:
            success, frame = cap.read()
            if not success:
                break

            # Flip like a mirror so the collected data matches
            # predict_live.py, which also flips the frame.
            frame = cv2.flip(frame, 1)

            # MediaPipe expects RGB; OpenCV gives BGR.
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = hands.process(rgb_frame)

            # Landmarks of the detected hand in this frame (None if no hand).
            current_row = None
            if results.multi_hand_landmarks:
                for hand_landmarks in results.multi_hand_landmarks:
                    current_row = landmarks_to_row(hand_landmarks)
                    mp_draw.draw_landmarks(
                        frame, hand_landmarks, mp_hands.HAND_CONNECTIONS
                    )

            draw_overlay(frame, current_label)
            cv2.imshow(WINDOW_NAME, frame)

            key = cv2.waitKey(1) & 0xFF

            if key in GESTURE_KEYS:
                current_label = GESTURE_KEYS[key]
                print("Selected gesture:", current_label)

            elif key == ord(" "):
                if current_label is None:
                    print("Select a gesture first!")
                elif current_row is None:
                    print("No hand detected!")
                else:
                    save_sample(current_row, current_label)
                    print("Sample saved:", current_label)

            elif key == ord("q"):
                break

    cap.release()
    cv2.destroyAllWindows()
    print("Dataset collection stopped!")


if __name__ == "__main__":
    main()