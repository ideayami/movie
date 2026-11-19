import os
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

client_file = os.environ.get("GOOGLE_CLIENT_SECRET_FILE", "client_secret.json")
flow = InstalledAppFlow.from_client_secrets_file(client_file, SCOPES)
credentials = flow.run_local_server(port=0, prompt="consent", access_type="offline")
print("\n=== Copy this refresh token to GitHub Secret YOUTUBE_REFRESH_TOKEN ===\n")
print(credentials.refresh_token)
print("\nDo not commit this token or share it.")
