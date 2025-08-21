# email_agent_groq.py
# Email Agent using Groq or Gemini AI to draft replies
import os
import base64
from email.message import EmailMessage
from typing import Optional
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
# import google.generativeai as genai
from dotenv import load_dotenv
load_dotenv()
import google.generativeai as genai
from supabase import create_client, Client
import uuid


# Groq SDK
# from groq import Groq
DEFAULT_GEMINI_MODEL = "gemini-1.5-pro"

# ---------- CONFIG ----------
SCOPES = [
    "https://www.googleapis.com/auth/gmail.compose",
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.readonly",
]
CREDENTIALS_FILE = "credentials.json"  # download from Google Cloud Console
TOKEN_FILE = "token.json"
MAX_UNREAD = 1
# DEFAULT_GROQ_MODEL = "llama-3.3-70b-versatile"
DEFAULT_GROQ_MODEL = "llama-3.1-8b-instant"

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY")
supabase: Client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
# ----------------------------


def get_gmail_service():
    """Authenticate and return Gmail API service"""
    creds = None
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())
    return build("gmail", "v1", credentials=creds)

def list_unread_messages(service, max_results=MAX_UNREAD):
    resp = service.users().messages().list(
        userId="me",
        q="is:unread in:inbox",  # exclude drafts
        maxResults=max_results
    ).execute()
    return resp.get("messages", [])



def get_message_full(service, msg_id):
    return service.users().messages().get(userId="me", id=msg_id, format="full").execute()


def get_thread(service, thread_id):
    return service.users().threads().get(userId="me", id=thread_id, format="full").execute()


def decode_part_data(data_b64):
    return base64.urlsafe_b64decode(data_b64.encode("utf-8")).decode("utf-8", errors="replace")


def extract_headers(message):
    headers = {}
    for h in message.get("payload", {}).get("headers", []):
        headers[h["name"]] = h["value"]
    return headers


def extract_text_from_message(message):
    payload = message.get("payload", {})
    if "parts" not in payload:
        data = payload.get("body", {}).get("data")
        return decode_part_data(data) if data else ""
    for part in payload.get("parts", []):
        if part.get("mimeType") == "text/plain":
            data = part.get("body", {}).get("data")
            if data:
                return decode_part_data(data)
    part = payload.get("parts", [])[0]
    data = part.get("body", {}).get("data")
    return decode_part_data(data) if data else ""


# def generate_reply_with_groq(thread_subject: str, thread_history: str, latest_message: str) -> str:
#     api_key = os.getenv("GROQ_API_KEY")  # <-- keep your GROQ_API_KEY in .env
#     if not api_key:
#         raise RuntimeError("❌ Set your GROQ_API_KEY environment variable first!")

#     client = Groq(api_key=api_key)

#     system_msg = {
#         "role": "system",
#         "content": "You are a professional email assistant. Draft a short, polite reply (2-6 sentences) that continues the thread. Do not add signatures.",
#     }
#     user_msg = {
#         "role": "user",
#         "content": (
#             f"Subject: {thread_subject}\n\n"
#             f"Thread history:\n{thread_history}\n\n"
#             f"Latest message:\n{latest_message}\n\n"
#             "Write the reply body only:"
#         ),
#     }

#     try:
#         resp = client.chat.completions.create(
#             messages=[system_msg, user_msg],
#             model=DEFAULT_GROQ_MODEL,  # "llama-3.3-70b-versatile"
#             temperature=0.2,
#             max_completion_tokens=400,
#         )
#         return resp.choices[0].message.content.strip()
#     except Exception as e:
#         print(f"⚠️ Groq error: {e}")
#         return "Thanks for the update — I’ll follow up shortly."

    

def generate_reply_with_gemini(thread_subject: str, thread_history: str, latest_message: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY")  # .env main GEMINI_API_KEY rakho
    if not api_key:
        raise RuntimeError("❌ Set your GEMINI_API_KEY environment variable first!")

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-1.5-flash")

    prompt = f"""
You are a professional email assistant.
Draft a short, polite reply (2–6 sentences) that continues the thread.
Do not add signatures.

Subject: {thread_subject}

Thread history:
{thread_history}

Latest message:
{latest_message}

Write the reply body only:
"""

    try:
        resp = model.generate_content(prompt)
        return resp.text.strip()
    except Exception as e:
        print(f"⚠️ Gemini error: {e}")
        return "Thanks for the update — I’ll follow up shortly."

# ------------------- DRAFT + MARK -------------------
def create_draft_for_thread(service, thread_id: str, to_addr: str, subject: str, in_reply_to: Optional[str], body_text: str):
    msg = EmailMessage()
    msg["To"] = to_addr
    msg["From"] = "me"
    msg["Subject"] = subject if subject.lower().startswith("re:") else "Re: " + subject
    if in_reply_to:
        msg["In-Reply-To"] = in_reply_to
        msg["References"] = in_reply_to
    msg.set_content(body_text)

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    draft_body = {"message": {"raw": raw, "threadId": thread_id}}
    draft = service.users().drafts().create(userId="me", body=draft_body).execute()
    return draft


def mark_message_read(service, msg_id):
    service.users().messages().modify(
        userId="me", id=msg_id, body={"removeLabelIds": ["UNREAD"]}
    ).execute()


# ------------------- MAIN -------------------
# def process_unread_messages():
#     service = get_gmail_service()
#     unread = list_unread_messages(service)
#     if not unread:
#         print("📭 No unread messages.")
#         return

#     for m in unread:
#         msg_id = m["id"]
#         message = get_message_full(service, msg_id)
#         headers = extract_headers(message)
#         thread_id = message.get("threadId")
#         subject = headers.get("Subject", "(no subject)")
#         from_header = headers.get("From", "")
#         message_id_header = headers.get("Message-ID") or headers.get("Message-Id")

#         latest_text = extract_text_from_message(message)

#         # get recent thread history
#         if thread_id:
#             thread = get_thread(service, thread_id)
#             msgs = thread.get("messages", [])
#             history_texts = []
#             for tm in msgs[-1:]:
#                 hdrs = extract_headers(tm)
#                 author = hdrs.get("From", "")
#                 part_text = extract_text_from_message(tm)
#                 history_texts.append(f"{author}: {part_text[:400]}")
#             thread_history = "\n\n".join(history_texts)
#         else:
#             thread_history = ""

#         # reply_body = generate_reply_with_groq(subject, thread_history, latest_text)
#         reply_body = generate_reply_with_gemini(subject, thread_history, latest_text)
#         draft = create_draft_for_thread(
#             service, thread_id, from_header, subject, message_id_header, reply_body
#         )
#         print(f"✅ Created draft {draft.get('id')} for message {msg_id}")
#         mark_message_read(service, msg_id)
#         print(f"📌 Marked {msg_id} as read.")

# ------------------- MAIN -------------------
# def process_unread_messages():
#     service = get_gmail_service()
#     unread = list_unread_messages(service)
#     if not unread:
#         print("📭 No unread messages.")
#         return

#     m = unread[0]
#     msg_id = m["id"]
#     message = get_message_full(service, msg_id)
#     headers = extract_headers(message)
#     thread_id = message.get("threadId")
#     subject = headers.get("Subject", "(no subject)")
#     from_header = headers.get("From", "")
#     message_id_header = headers.get("Message-ID") or headers.get("Message-Id")

#     latest_text = extract_text_from_message(message)

#     # get recent thread history
#     if thread_id:
#         thread = get_thread(service, thread_id)
#         msgs = thread.get("messages", [])
#         history_texts = []
#         for tm in msgs[-1:]:  # only last message
#             hdrs = extract_headers(tm)
#             author = hdrs.get("From", "")
#             part_text = extract_text_from_message(tm)
#             history_texts.append(f"{author}: {part_text[:200]}")
#         thread_history = "\n\n".join(history_texts)
#     else:
#         thread_history = ""

#     reply_body = generate_reply_with_gemini(subject, thread_history, latest_text)
#     draft = create_draft_for_thread(
#         service, thread_id, from_header, subject, message_id_header, reply_body
#     )
#     print(f"✅ Created draft {draft.get('id')} for message {msg_id}")
#     mark_message_read(service, msg_id)
#     print(f"📌 Marked {msg_id} as read.")

# ------------------- MAIN -------------------
def process_unread_messages():
    service = get_gmail_service()
    unread = list_unread_messages(service)
    if not unread:
        print("📭 No unread messages.")
        return

    m = unread[0]
    msg_id = m["id"]
    message = get_message_full(service, msg_id)
    headers = extract_headers(message)
    thread_id = message.get("threadId")
    subject = headers.get("Subject", "(no subject)")
    from_header = headers.get("From", "")
    message_id_header = headers.get("Message-ID") or headers.get("Message-Id")

    latest_text = extract_text_from_message(message)

    # get recent thread history
    if thread_id:
        thread = get_thread(service, thread_id)
        msgs = thread.get("messages", [])
        history_texts = []
        for tm in msgs[-1:]:  # only last message
            hdrs = extract_headers(tm)
            author = hdrs.get("From", "")
            part_text = extract_text_from_message(tm)
            history_texts.append(f"{author}: {part_text[:200]}")
        thread_history = "\n\n".join(history_texts)
    else:
        thread_history = ""

    # Generate AI reply
    reply_body = generate_reply_with_gemini(subject, thread_history, latest_text)

    # Create Gmail draft
    draft = create_draft_for_thread(
        service, thread_id, from_header, subject, message_id_header, reply_body
    )
    print(f"✅ Created draft {draft.get('id')} for message {msg_id}")
    mark_message_read(service, msg_id)
    print(f"📌 Marked {msg_id} as read.")

    # Save to Supabase after draft creation
    save_to_supabase(thread_id, subject, reply_body)

def save_to_supabase(thread_id, thread_subject, ai_reply):
    """
    Save Gmail thread info and AI reply into 'email_agent_new' table
    """
    supabase.table("email_agent_new").insert({
        "thread_subject": thread_subject,
        "gmail_thread_id": thread_id,
        "ai_reply": ai_reply
    }).execute()
    
    print("✅ Thread + AI reply saved to Supabase successfully!")



if __name__ == "__main__":
    process_unread_messages()
    # service = gmail_authenticate()
    # email = fetch_latest_email(service)

    # if email:
    #     print(f"📧 New Email from {email['sender']}: {email['subject']}")
    #     ai_reply = generate_reply_with_groq(email["subject"], email["body"])
    #     print("🤖 AI Reply:", ai_reply)

    #     # Send reply back via Gmail
    #     send_email(service, email["sender"], email["subject"], ai_reply)

    #     # Save everything into Supabase
    #     save_to_supabase(email["subject"], email["sender"], email["body"], ai_reply)