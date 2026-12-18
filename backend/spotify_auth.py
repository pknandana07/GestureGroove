import secrets
import requests

from urllib.parse import urlencode
from requests.auth import HTTPBasicAuth

from backend.spotify_config import (
    SPOTIFY_CLIENT_ID,
    SPOTIFY_CLIENT_SECRET,
    SPOTIFY_REDIRECT_URI
)


SPOTIFY_AUTH_URL = "https://accounts.spotify.com/authorize"
SPOTIFY_TOKEN_URL = "https://accounts.spotify.com/api/token"


SCOPES = [
    "user-read-playback-state",
    "user-modify-playback-state",
    "user-read-currently-playing",
    "user-library-modify",
    "user-library-read",
    "user-read-recently-played"
]


def generate_state():
    return secrets.token_urlsafe(16)


def get_authorization_url(state):

    params = {
        "client_id": SPOTIFY_CLIENT_ID,
        "response_type": "code",
        "redirect_uri": SPOTIFY_REDIRECT_URI,
        "scope": " ".join(SCOPES),
        "state": state
    }

    return f"{SPOTIFY_AUTH_URL}?{urlencode(params)}"


def exchange_code_for_token(code):

    data = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": SPOTIFY_REDIRECT_URI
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

    return response.json()