import time

import requests

from backend.token_manager import get_valid_access_token


SPOTIFY_API_BASE = "https://api.spotify.com/v1"

REQUEST_TIMEOUT = 10


class SpotifyError(Exception):
    """An error with a message that is safe to show to the user."""

    def __init__(self, message, status_code=502):
        super().__init__(message)
        self.status_code = status_code


# Get authorization headers
def get_headers():

    try:
        access_token = get_valid_access_token()

    except (ValueError, requests.RequestException) as error:
        raise SpotifyError(
            "Spotify is not connected. Open http://127.0.0.1:8000/login first.",
            status_code=401
        ) from error

    return {
        "Authorization": f"Bearer {access_token}"
    }


# Read Spotify's error reason
def _error_reason(response):

    try:
        body = response.json()

    except ValueError:
        return ""

    error = body.get("error") if isinstance(body, dict) else None

    if isinstance(error, dict):
        return error.get("reason", "")

    return ""


# Send a request to Spotify
def spotify_request(method, path, **kwargs):

    try:
        response = requests.request(
            method,
            f"{SPOTIFY_API_BASE}{path}",
            headers=get_headers(),
            timeout=REQUEST_TIMEOUT,
            **kwargs
        )

    except requests.RequestException as error:
        raise SpotifyError(
            "Could not reach Spotify.",
            status_code=502
        ) from error

    if response.ok:
        return response

    status = response.status_code
    reason = _error_reason(response)

    if status == 401:
        raise SpotifyError(
            "Spotify login expired. Open /login again.",
            status_code=401
        )

    if status == 403 and reason == "PREMIUM_REQUIRED":
        raise SpotifyError(
            "Spotify Premium is required to control playback.",
            status_code=403
        )

    if status == 403:
        raise SpotifyError(
            "Spotify refused the command (403). Check your account permissions.",
            status_code=403
        )

    if status == 404:
        raise SpotifyError(
            "No active Spotify device. Open Spotify and play something once.",
            status_code=404
        )

    if status == 429:
        wait = response.headers.get("Retry-After", "a few")
        raise SpotifyError(
            f"Spotify rate limit reached. Try again in {wait} seconds.",
            status_code=429
        )

    raise SpotifyError(
        f"Spotify returned an error ({status}).",
        status_code=502
    )


# After a skip, start playback if Spotify left it paused
def _ensure_playing():

    # Give Spotify a moment to switch tracks
    time.sleep(0.5)

    try:
        response = spotify_request("GET", "/me/player")

        # 204 means no active device / no playback state
        if response.status_code == 204:
            return

        try:
            is_playing = response.json().get("is_playing", False)

        except ValueError:
            return

        if not is_playing:
            spotify_request("PUT", "/me/player/play")

    except SpotifyError:
        # The skip itself worked, so do not fail the whole request
        pass


# Check whether Spotify is currently playing
def _is_playing():

    try:
        response = spotify_request("GET", "/me/player")

        if response.status_code == 204:
            return False

        return response.json().get("is_playing", False)

    except (SpotifyError, ValueError):
        return False


# Play music
def play_music():

    try:
        spotify_request("PUT", "/me/player/play")

    except SpotifyError as error:

        # Spotify answers 403 when you press play while it is already
        # playing. That is not a real error, so report success.
        if error.status_code == 403 and _is_playing():
            return "Music is already playing!"

        raise

    return "Music playback started!"


# Pause music
def pause_music():

    spotify_request("PUT", "/me/player/pause")

    return "Music playback paused!"


# Skip to next track
def next_track():

    spotify_request("POST", "/me/player/next")
    _ensure_playing()

    return "Skipped to the next track!"


# Play previous track
def previous_track():

    spotify_request("POST", "/me/player/previous")
    _ensure_playing()

    return "Playing previous track!"


# Save current track to library
def like_track():

    response = spotify_request(
        "GET",
        "/me/player/currently-playing"
    )

    if response.status_code == 204:
        return "No track is currently playing!"

    try:
        item = response.json().get("item")

    except ValueError:
        item = None

    if not item or not item.get("uri"):
        return "No track is currently playing!"

    spotify_request(
        "PUT",
        "/me/library",
        params={"uris": item["uri"]}
    )

    return "Track added to your Spotify library!"


# Get currently playing track
def get_current_track():

    response = spotify_request(
        "GET",
        "/me/player/currently-playing"
    )

    if response.status_code == 204:
        return None

    try:
        data = response.json()

    except ValueError:
        return None

    track = data.get("item")

    if not track:
        return None

    artists = [
        artist["name"]
        for artist in track.get("artists", [])
    ]

    album = track.get("album", {})
    images = album.get("images", [])

    return {
        "title": track.get("name"),
        "artist": ", ".join(artists),
        "album_art": images[0]["url"] if images else None,
        "is_playing": data.get("is_playing", False),
        "progress_ms": data.get("progress_ms", 0),
        "duration_ms": track.get("duration_ms", 0)
    }


# Get Liked Songs
def get_liked_songs(limit=20):

    response = spotify_request(
        "GET",
        "/me/tracks",
        params={
            "limit": limit,
            "offset": 0
        }
    )

    data = response.json()

    songs = []

    for item in data.get("items", []):

        track = item.get("track")

        if not track:
            continue

        artists = [
            artist["name"]
            for artist in track.get("artists", [])
        ]

        images = track.get("album", {}).get("images", [])

        songs.append({
            "id": track.get("id"),
            "title": track.get("name"),
            "artist": ", ".join(artists),
            "album": track.get("album", {}).get("name"),
            "album_art": images[0]["url"] if images else None,
            "uri": track.get("uri")
        })

    return songs


# Get Recently Played Songs
def get_recently_played(limit=20):

    response = spotify_request(
        "GET",
        "/me/player/recently-played",
        params={
            "limit": limit
        }
    )

    data = response.json()

    songs = []

    for item in data.get("items", []):

        track = item.get("track")

        if not track:
            continue

        artists = [
            artist["name"]
            for artist in track.get("artists", [])
        ]

        images = track.get("album", {}).get("images", [])

        songs.append({
            "id": track.get("id"),
            "title": track.get("name"),
            "artist": ", ".join(artists),
            "album": track.get("album", {}).get("name"),
            "album_art": images[0]["url"] if images else None,
            "played_at": item.get("played_at"),
            "uri": track.get("uri")
        })

    return songs