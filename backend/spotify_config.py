
import os
from dotenv import load_dotenv

load_dotenv()

SPOTIFY_CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
SPOTIFY_CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")
SESSION_SECRET = os.getenv("SESSION_SECRET")

SPOTIFY_REDIRECT_URI = "http://127.0.0.1:8000/callback"

if not SPOTIFY_CLIENT_ID or not SPOTIFY_CLIENT_SECRET or not SESSION_SECRET:
    raise ValueError("Required environment variables are missing.")

print("Spotify configuration loaded successfully!")
