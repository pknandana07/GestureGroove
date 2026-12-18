# GestureGroove 🎵

GestureGroove lets you control Spotify with hand gestures in front of a webcam. MediaPipe finds the hand landmarks, a Random Forest classifier that I trained on my own data recognises the gesture, and a FastAPI backend sends the matching command to the Spotify Web API.

| Gesture | Action |
|---|---|
| Open palm | Play |
| Fist | Pause |
| Peace sign | Next song |
| Thumbs up | Add the current song to Liked Songs |
| None (other hand poses) | No action |

The project also has a small web page that shows the current song, your liked songs and recently played songs, and has a button to start and stop gesture control.

## How it works

1. OpenCV reads frames from the webcam.
2. MediaPipe detects 21 hand landmarks (x, y, z) in each frame.
3. The landmarks are made relative to the wrist and scaled, so the result doesn't depend on where the hand is in the frame or how far it is from the camera.
4. The Random Forest model predicts the gesture and a confidence value.
5. A gesture only counts if the confidence is at least 80% and it is held for 8 frames in a row. There is also a 1.5 second cooldown between actions, so one gesture doesn't trigger a command many times.
6. The command is sent to the FastAPI backend, which calls the Spotify Web API.

## Dataset and model

I collected the dataset myself with `collect_data.py`. Each sample is the 63 landmark values of one hand plus a label. The frame is mirrored while collecting, the same way as in live prediction, so the two match.

| Gesture | Samples |
|---|---:|
| Fist | 382 |
| Peace | 301 |
| Open palm | 194 |
| Thumbs up | 186 |
| None | 166 |
| **Total** | **1,229** |

The model is a Random Forest with 100 trees and balanced class weights. It got 89.43% accuracy on a held-out test set (20% of the data).

Things to keep in mind:

- All samples were collected by one person on one webcam, so accuracy will probably be lower for other people and cameras.
- The "none" class is there so other detected hand poses aren't forced into one of the four gestures.

## Project structure

```text
GestureGroove/
  backend/
    main.py               FastAPI app (login, Spotify controls, start/stop gesture control)
    spotify_auth.py       Spotify login (OAuth)
    spotify_config.py     Reads settings from .env
    spotify_controls.py   Calls to the Spotify Web API
    token_manager.py      Saves and refreshes the Spotify tokens
    collect_data.py       Collects training data from the webcam
    check_dataset.py      Counts samples per gesture
    preprocess.py         Normalisation and train/test split
    train_model.py        Trains the model and saves it
    predict_live.py       Live gesture recognition
  frontend/
    index.html
    style.css
    script.js
  data/                   Created locally during data collection
  models/
    gesture_model.pkl     Pretrained model included
  requirements.txt
  .env.example
  .gitignore
  README.md
```

## What you need

- Python 3.12
- A webcam
- Spotify Premium (Spotify only allows playback control for Premium accounts)
- A Spotify app created in the Spotify Developer Dashboard

While a Spotify app is in Development Mode, only accounts added under "Users and Access" in the dashboard can log in, so add your own account there first.

## Setup

1. Clone the repository and go into the folder.

```bash
git clone https://github.com/pknandana07/GestureGroove.git
cd GestureGroove
```

2. Create a virtual environment and install the packages.

```bash
python3.12 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

3. In the Spotify Developer Dashboard, create an app and add this redirect URI:

```text
http://127.0.0.1:8000/callback
```

4. Copy `.env.example` to `.env`.

```bash
cp .env.example .env
```

Fill in your Spotify Client ID, Client Secret and a long random string for `SESSION_SECRET`.

**Never upload `.env` to GitHub or share your Spotify credentials.**

## Running it

Start the backend from the project folder:

```bash
uvicorn backend.main:app --reload
```

In a second terminal, start the frontend:

```bash
python3 -m http.server 5500 --directory frontend
```

Then:

1. Open [http://127.0.0.1:8000/login](http://127.0.0.1:8000/login) once and allow access to your Spotify account.
2. Open Spotify on any device and play a song once. The Spotify API needs an active playback device to control.
3. Open [http://127.0.0.1:5500](http://127.0.0.1:5500) and start gesture control. Allow camera access if your computer asks.

You can also run gesture recognition without the web page:

```bash
python backend/predict_live.py          # Dry run: only prints what it would do
python backend/predict_live.py --live   # Sends real commands to Spotify
```

Press Q in the camera window to quit.

## Training your own model

The original dataset is not included in the GitHub repository. You can collect your own samples and train a new model using:

```bash
python backend/collect_data.py     # Keys 1 to 5 choose the gesture, SPACE saves a sample, Q quits
python backend/check_dataset.py    # Shows how many samples each gesture has
python backend/train_model.py      # Trains and saves models/gesture_model.pkl
```

Try to collect at least 150 samples per gesture, and vary your distance from the camera, the hand angle and the lighting.

## Known problems

- Spotify has to be open on some device. If it isn't, the command fails with a "no active device" message.
- Skipping a song sometimes doesn't start playing it until Spotify is in the foreground, especially in the web player. The Spotify desktop app works more reliably.
- Accuracy drops in dim light or when the hand is partly out of the frame.
- The login tokens are stored in a local file, so each computer needs to log in once.

## Possible improvements

- Collect data from more people and cameras.
- Add more gestures, for example for volume.
- Show the gesture and confidence in the web page.

---

**GestureGroove — Your hands, your music, your control.**
