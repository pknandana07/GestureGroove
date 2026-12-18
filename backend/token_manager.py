import json
import os
import threading
import time

import requests

from requests.auth import HTTPBasicAuth

from backend.spotify_config import (
    SPOTIFY_CLIENT_ID,
    SPOTIFY_CLIENT_SECRET
)

SPOTIFY_TOKEN_URL = "https://accounts.spotify.com/api/token"

# Tokens are saved in this file so you do not have to log in
# again after every restart.
# IMPORTANT: add ".spotify_tokens.json" to .gitignore (it contains secrets).
TOKEN_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    ".spotify_tokens.json"
)

# Refresh a little early so a token never expires in the middle of a request
EXPIRY_BUFFER_SECONDS = 60

# RLock because get_valid_access_token() holds the lock
# while it calls refresh_access_token()
_lock = threading.RLock()

# In-memory copy of the tokens
token_data = {}


def _write_tokens_to_disk():

    # Write to a temp file first, then swap it in. If the program crashes
    # mid-write, the old token file stays intact instead of being corrupted.
    temp_file = TOKEN_FILE + ".tmp"

    # Owner-only permissions (0o600). Windows ignores this, which is fine.
    fd = os.open(
        temp_file,
        os.O_WRONLY | os.O_CREAT | os.O_TRUNC,
        0o600
    )

    with os.fdopen(fd, "w") as file:
        json.dump(token_data, file)

    os.replace(temp_file, TOKEN_FILE)


def _load_tokens_from_disk():

    global token_data

    if token_data or not os.path.exists(TOKEN_FILE):
        return

    try:
        with open(TOKEN_FILE, "r") as file:
            token_data = json.load(file)

    except (OSError, json.JSONDecodeError):
        token_data = {}


def save_tokens(response_data):

    global token_data

    with _lock:

        new_tokens = response_data.copy()

        # Calculate when the access token expires
        new_tokens["expires_at"] = (
            time.time() + response_data["expires_in"]
        )

        # Spotify does not always return a new refresh token
        # when refreshing, so keep the existing one
        if "refresh_token" not in new_tokens and token_data.get("refresh_token"):
            new_tokens["refresh_token"] = token_data["refresh_token"]

        token_data = new_tokens

        _write_tokens_to_disk()


def has_tokens():

    with _lock:
        _load_tokens_from_disk()
        return bool(token_data)


def refresh_access_token():

    with _lock:

        if not token_data.get("refresh_token"):
            raise ValueError("No refresh token available. Log in again.")

        data = {
            "grant_type": "refresh_token",
            "refresh_token": token_data["refresh_token"]
        }

        response = requests.post(
            SPOTIFY_TOKEN_URL,
            data=data,
            auth=HTTPBasicAuth(
                SPOTIFY_CLIENT_ID,
                SPOTIFY_CLIENT_SECRET
            ),
            timeout=10
        )

        response.raise_for_status()

        save_tokens(response.json())

        return token_data["access_token"]


def get_valid_access_token():

    with _lock:

        _load_tokens_from_disk()

        if not token_data:
            raise ValueError("Spotify tokens are not available.")

        # Check whether the access token has expired (or is about to)
        if time.time() >= token_data["expires_at"] - EXPIRY_BUFFER_SECONDS:
            return refresh_access_token()

        return token_data["access_token"]