import os
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

def get_credentials():
    creds = None
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file("client_secrets.json", SCOPES)
            creds = flow.run_local_server(port=0)
        with open("token.json", "w", encoding="utf-8") as token:
            token.write(creds.to_json())
    return creds

def upload_short(file_path, title, description):
    creds = get_credentials()
    youtube = build("youtube", "v3", credentials=creds)

    request = youtube.videos().insert(
        part="snippet,status",
        body={
            "snippet": {
                "title": title,
                "description": description,
                "categoryId": "27"
            },
            "status": {
                "privacyStatus": "public",
                "selfDeclaredMadeForKids": False
            }
        },
        media_body=MediaFileUpload(file_path, chunksize=-1, resumable=True)
    )
    response = request.execute()
    print("Uploaded Video ID:", response["id"])

if __name__ == "__main__":
    upload_short(
        "final_short.mp4",
        "బ్యాంక్ అకౌంట్‌కు 'Kill Switch'! RBI కొత్త సేఫ్టీ రూల్స్ ఇవే #Shorts",
        "ఆన్‌లైన్ స్కామ్స్ నుండి మన డబ్బును కాపాడటానికి RBI పరిశీలిస్తున్న కొత్త భద్రతా చర్యలు! #TeluguTech #UPI #Shorts"
    )