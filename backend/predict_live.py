import argparse
import os
import threading
import time

import cv2
import joblib
import numpy as np
import mediapipe as mp
import requests


# Find project directory
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Location of trained model
MODEL_FILE = os.path.join(PROJECT_DIR, "models", "gesture_model.pkl")

# Where the FastAPI backend runs
BACKEND_URL = "http://127.0.0.1:8000"

# Gesture label (same names as in gestures.csv) -> backend action.
# A label that is not listed here (for example a "neutral" class)
# does nothing.
GESTURE_ACTIONS = {
    "open_palm": "play",
    "fist": "pause",
    "peace": "next",
    "thumbs_up": "like"
}

# Ignore predictions below this confidence (percent)
MIN_CONFIDENCE = 80

# A gesture must stay stable for this many frames before it triggers
HOLD_FRAMES = 8

# Minimum time between two actions (seconds)
COOLDOWN_SECONDS = 1.5

# How long to wait for the backend (seconds). Skips can take a few
# Spotify requests, so this must be longer than a single call.
REQUEST_TIMEOUT = 10

# Last message shown on screen (updated by the background thread)
status = {"message": "Waiting for a gesture..."}


# Normalize hand landmarks
def normalize_landmarks(landmarks):

    landmarks = np.array(landmarks)

    # Use wrist as reference point
    wrist = landmarks[0]

    relative_landmarks = landmarks - wrist

    # Find largest absolute coordinate
    max_value = np.max(np.abs(relative_landmarks))

    # Avoid division by zero
    if max_value == 0:
        return relative_landmarks

    # Normalize coordinates
    normalized = relative_landmarks / max_value

    return normalized


# Send one action to the backend.
# Runs in a background thread so the webcam window never freezes.
def send_action(action, dry_run):

    if dry_run:
        status["message"] = f"[dry run] {action}"
        print(f"[dry run] would call POST /spotify/{action}")
        return

    try:
        response = requests.post(
            f"{BACKEND_URL}/spotify/{action}",
            timeout=REQUEST_TIMEOUT
        )

        try:
            body = response.json()

        except ValueError:
            body = {}

        if response.ok:
            status["message"] = body.get("message", "Done")

        else:
            status["message"] = f"Error: {body.get('detail', response.status_code)}"

    except requests.RequestException:
        status["message"] = "Backend not reachable"


# Decides when a gesture is allowed to trigger an action:
# stable for HOLD_FRAMES frames, once per hold, with a cooldown.
class GestureTrigger:

    def __init__(self, hold_frames, cooldown):
        self.hold_frames = hold_frames
        self.cooldown = cooldown
        self.current = None
        self.count = 0
        self.fired = False
        self.last_fire_time = 0.0

    # Call once per frame. Pass None when there is no usable gesture.
    # Returns the gesture to trigger, or None.
    def update(self, gesture):

        # Gesture changed (or hand left): start counting again
        if gesture != self.current:
            self.current = gesture
            self.count = 0
            self.fired = False

        if gesture is None:
            return None

        self.count += 1

        cooldown_over = (
            time.time() - self.last_fire_time >= self.cooldown
        )

        if self.count >= self.hold_frames and not self.fired and cooldown_over:
            self.fired = True
            self.last_fire_time = time.time()
            return gesture

        return None


# Draw text on the frame
def put_text(frame, text, y, color=(0, 255, 0), scale=0.7):

    cv2.putText(
        frame,
        text,
        (10, y),
        cv2.FONT_HERSHEY_SIMPLEX,
        scale,
        color,
        2
    )


# Main function
def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--live",
        action="store_true",
        help="Send real commands to the Spotify backend (default: dry run)"
    )

    args = parser.parse_args()

    dry_run = not args.live

    if not os.path.exists(MODEL_FILE):
        print("Model not found. Run train_model.py first.")
        return

    # Load trained model
    model = joblib.load(MODEL_FILE)

    print("GestureGroove model loaded successfully!")
    print("Mode:", "DRY RUN (no Spotify needed)" if dry_run else "LIVE")

    trigger = GestureTrigger(HOLD_FRAMES, COOLDOWN_SECONDS)

    # Open webcam
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("Error: Could not open webcam.")
        return

    # Initialize MediaPipe Hands
    mp_hands = mp.solutions.hands
    mp_drawing = mp.solutions.drawing_utils

    with mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        min_detection_confidence=0.7,
        min_tracking_confidence=0.7
    ) as hands:

        while True:

            # Read webcam frame
            success, frame = cap.read()

            if not success:
                print("Could not read webcam frame.")
                break

            # Flip frame like a mirror.
            # collect_data.py flips the frame too, so training data
            # and live data match.
            frame = cv2.flip(frame, 1)

            # Convert BGR to RGB
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            # Detect hand
            results = hands.process(rgb_frame)

            # Gesture that is allowed to trigger an action (if any)
            gesture = None

            if results.multi_hand_landmarks:

                # Get first detected hand
                hand_landmarks = results.multi_hand_landmarks[0]

                # Draw hand landmarks
                mp_drawing.draw_landmarks(
                    frame,
                    hand_landmarks,
                    mp_hands.HAND_CONNECTIONS
                )

                # Extract 21 landmarks
                landmarks = np.array([
                    [point.x, point.y, point.z]
                    for point in hand_landmarks.landmark
                ])

                # Normalize landmarks
                normalized = normalize_landmarks(landmarks)

                # Convert 21 landmarks into 63 features
                features = normalized.flatten().reshape(1, -1)

                # One call gives both the prediction and the confidence
                probabilities = model.predict_proba(features)[0]
                best_index = int(np.argmax(probabilities))
                prediction = model.classes_[best_index]
                confidence = probabilities[best_index] * 100

                confident = confidence >= MIN_CONFIDENCE

                if confident and prediction in GESTURE_ACTIONS:
                    gesture = prediction

                color = (0, 255, 0) if confident else (0, 165, 255)

                # Display predicted gesture
                put_text(frame, f"Gesture: {prediction}", 40, color, 1)

                # Display confidence
                put_text(frame, f"Confidence: {confidence:.1f}%", 80, color)

            else:

                # No hand detected
                put_text(frame, "No hand detected", 40, (0, 0, 255), 1)

            # Trigger an action if the gesture was held long enough
            fired = trigger.update(gesture)

            if fired:
                action = GESTURE_ACTIONS[fired]

                threading.Thread(
                    target=send_action,
                    args=(action, dry_run),
                    daemon=True
                ).start()

            # Show mode and the last action result
            mode_text = "Mode: DRY RUN" if dry_run else "Mode: LIVE"
            put_text(frame, mode_text, 120, (255, 255, 0))
            put_text(frame, status["message"], frame.shape[0] - 15, (255, 255, 255))

            # Show webcam window
            cv2.imshow("GestureGroove - Live Prediction", frame)

            # Press Q to quit
            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):
                break

    # Release webcam
    cap.release()

    # Close all OpenCV windows
    cv2.destroyAllWindows()


# Run main function
if __name__ == "__main__":
    main()