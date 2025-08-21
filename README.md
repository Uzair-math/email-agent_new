📧 Email Agent with Groq

The Email Agent with Groq is a Python script that acts as an AI-powered Gmail assistant.
It connects to your Gmail inbox, fetches unread emails, understands the conversation thread, and drafts professional replies using Groq LLM (Llama-3.3-70B).

This tool is designed for productivity: helping you stay on top of emails while still reviewing drafts before sending.

🚀 Features

✅ Authenticate securely with Gmail API (OAuth2)

✅ Fetch and process a limited number of unread emails (configurable)

✅ Preserve full thread context & history

✅ Generate polite, professional replies via Groq LLM

✅ Save AI-generated replies as Gmail drafts (safe for review)

✅ Automatically mark messages as read after processing

⚙️ Installation

Make sure you have Python >=3.10 <3.14 installed.

1️⃣ Clone the repository
git clone https://github.com/your-username/email-agent-groq.git
cd email-agent-groq

2️⃣ Install dependencies

It’s recommended to use a virtual environment.

pip install -r requirements.txt

3️⃣ Set up Google API credentials

Go to Google Cloud Console

Enable the Gmail API

Download your OAuth client credentials as credentials.json

Place it in the project root

On first run, the script will prompt for browser authentication and save a token.json file.

🔑 Environment Variables

Create a .env file in the project root:

GROQ_API_KEY=your-groq-api-key
GROQ_MODEL=llama-3.3-70b-versatile

⚡ Usage

Run the script:

python email_agent_groq.py


What happens:

📥 Fetch up to 5 unread emails from Gmail (configurable via MAX_UNREAD)

🧠 Extract subject, history, and latest message

✍️ Generate a reply using Groq LLM

📤 Save reply as a draft in Gmail

📌 Mark the email as read

Example output:

✅ Created draft r-4928392 for message 17c82a9f8a123
📌 Marked 17c82a9f8a123 as read.

🛠️ Customization

Number of emails → Change MAX_UNREAD

Default model → Set DEFAULT_GROQ_MODEL

Reply style → Edit system prompt in generate_reply_with_groq()

Draft behavior → Modify create_draft_for_thread()

📂 Project Structure
email_agent_groq.py   # Main script
credentials.json      # Google OAuth credentials (you provide)
token.json            # Generated after first login
requirements.txt      # Dependencies
.env                  # API keys and config

🤝 Support

📚 Gmail API Docs

📚 Groq SDK Docs

🐙 GitHub Issues

✨ With Groq LLM + Gmail API, you can handle emails faster, smarter, and stress-free.


GROQ_API_KEY=
DEFAULT_GROQ_MODEL=llama-3.1-8b-instant
GEMINI_API_KEY=
SUPABASE_URL=
SUPABASE_ANON_KEY=