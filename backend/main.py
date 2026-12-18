
import logging
import os
import sys
import subprocess
import threading

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from starlette.middleware.sessions import SessionMiddleware

from backend.spotify_auth import (
    generate_state,
    get_authorization_url,
    exchange_code_for_token
)

from backend.token_manager import save_tokens, has_tokens
from backend.spotify_config import SESSION_SECRET

from backend.spotify_controls import (
    SpotifyError,
    play_music,
    pause_music,
    next_track,
    previous_track,
    like_track,
    get_current_track,
    get_liked_songs,
    get_recently_played
)


logger = logging.getLogger("gesturegroove")

app = FastAPI()


# -------------------------------
# CORS CONFIGURATION
# -------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# -------------------------------
# SESSION CONFIGURATION
# -------------------------------

app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET
)


# -------------------------------
# PROJECT PATHS
# -------------------------------

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PREDICT_SCRIPT = os.path.join(
    PROJECT_DIR,
    "backend",
    "predict_live.py"
)

gesture_process = None
gesture_lock = threading.Lock()


# -------------------------------
# GESTURE CONTROL
# -------------------------------

@app.post("/gesture/start")
def start_gesture():

    global gesture_process

    with gesture_lock:

        if gesture_process is not None and gesture_process.poll() is None:
            return {"message": "Gesture control is already running!"}

        if not os.path.exists(PREDICT_SCRIPT):
            raise HTTPException(
                status_code=500,
                detail="predict_live.py was not found."
            )

        try:
            gesture_process = subprocess.Popen(
                [sys.executable, PREDICT_SCRIPT, "--live"],
                cwd=PROJECT_DIR
            )

            return {"message": "Gesture control started!"}

        except Exception:
            logger.exception("Could not start gesture control")

            raise HTTPException(
                status_code=500,
                detail="Could not start gesture control."
            )


@app.post("/gesture/stop")
def stop_gesture():

    global gesture_process

    with gesture_lock:

        if gesture_process is None or gesture_process.poll() is not None:
            gesture_process = None
            return {"message": "Gesture control is not running!"}

        try:
            gesture_process.terminate()
            gesture_process.wait(timeout=5)

            gesture_process = None

            return {"message": "Gesture control stopped!"}

        except subprocess.TimeoutExpired:

            gesture_process.kill()
            gesture_process.wait()

            gesture_process = None

            return {"message": "Gesture control stopped!"}


# -------------------------------
# HOME
# -------------------------------

@app.get("/")
def home():

    return {
        "message": "GestureGroove backend is running!"
    }


# -------------------------------
# APPLICATION STATUS
# -------------------------------

@app.get("/status")
def status():

    return {
        "spotify_connected": has_tokens(),
        "gesture_running": (
            gesture_process is not None
            and gesture_process.poll() is None
        )
    }


# -------------------------------
# SPOTIFY AUTHENTICATION
# -------------------------------

@app.get("/login")
def spotify_login(request: Request):

    state = generate_state()

    request.session["spotify_state"] = state

    authorization_url = get_authorization_url(state)

    return RedirectResponse(authorization_url)


@app.get("/callback")
def spotify_callback(
    request: Request,
    code: str = None,
    state: str = None,
    error: str = None
):

    if error:
        raise HTTPException(
            status_code=400,
            detail=f"Spotify returned an error: {error}"
        )

    saved_state = request.session.pop("spotify_state", None)

    if not saved_state or state != saved_state:
        raise HTTPException(
            status_code=400,
            detail="Invalid OAuth state. Start again from http://127.0.0.1:8000/login"
        )

    if not code:
        raise HTTPException(
            status_code=400,
            detail="Authorization code not received"
        )

    try:
        token_data = exchange_code_for_token(code)
        save_tokens(token_data)

    except Exception:
        logger.exception("Spotify token exchange failed")

        raise HTTPException(
            status_code=502,
            detail="Spotify token exchange failed. Check backend logs."
        )

    return {
        "message": "Spotify connected successfully!",
        "access_token_received": bool(token_data.get("access_token")),
        "refresh_token_received": bool(token_data.get("refresh_token")),
        "expires_in": token_data.get("expires_in")
    }


# -------------------------------
# SPOTIFY ERROR HANDLING
# -------------------------------

def run_control(action):

    try:
        return {
            "message": action()
        }

    except SpotifyError as error:

        raise HTTPException(
            status_code=error.status_code,
            detail=str(error)
        )


# -------------------------------
# SPOTIFY MUSIC CONTROLS
# -------------------------------

@app.post("/spotify/play")
def spotify_play():

    return run_control(play_music)


@app.post("/spotify/pause")
def spotify_pause():

    return run_control(pause_music)


@app.post("/spotify/next")
def spotify_next():

    return run_control(next_track)


@app.post("/spotify/previous")
def spotify_previous():

    return run_control(previous_track)


@app.post("/spotify/like")
def spotify_like():

    return run_control(like_track)


# -------------------------------
# CURRENTLY PLAYING TRACK
# -------------------------------

@app.get("/spotify/current")
def spotify_current():

    try:
        track = get_current_track()

        return {
            "track": track
        }

    except SpotifyError as error:

        raise HTTPException(
            status_code=error.status_code,
            detail=str(error)
        )


# -------------------------------
# LIKED SONGS
# -------------------------------

@app.get("/spotify/liked")
def spotify_liked():

    try:
        songs = get_liked_songs()

        return {
            "songs": songs
        }

    except SpotifyError as error:

        raise HTTPException(
            status_code=error.status_code,
            detail=str(error)
        )


# -------------------------------
# RECENTLY PLAYED SONGS
# -------------------------------

@app.get("/spotify/recently-played")
def spotify_recently_played():

    try:
        songs = get_recently_played()

        return {
            "songs": songs
        }

    except SpotifyError as error:

        raise HTTPException(
            status_code=error.status_code,
            detail=str(error)
        )
