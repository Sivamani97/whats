# WhatsApp AI Chatbot (Python + Simple Frontend)

This archive contains a complete example project (backend + frontend) for:
- WhatsApp Cloud API webhook receiver (Flask)
- OpenAI integration for intent parsing
- A lightweight admin frontend to manage products (static HTML/JS)

## Contents
- app.py                 # Flask backend (webhook + API + serves frontend)
- requirements.txt       # Python dependencies
- .env.example           # Example environment variables (do NOT commit real keys)
- .gitignore
- products.json          # Simple product storage (sample data)
- static/
    - index.html         # Admin frontend to view/add/delete products
    - style.css
    - app.js
- README.md

## Quick run (local/testing)
1. Create a virtualenv and install:
   python -m venv venv
   source venv/bin/activate   # or venv\Scripts\activate on Windows
   pip install -r requirements.txt

2. Copy `.env.example` to `.env` and fill your keys (DO NOT share .env)
   - VERIFY_TOKEN, WHATSAPP_TOKEN, PHONE_NUMBER_ID, OPENAI_API_KEY, PORT(optional)

3. Run:
   python app.py

4. Expose local port with ngrok for Meta webhook verification:
   ngrok http 3000
   Use the ngrok URL + '/webhook' as your webhook callback URL in the Meta Developer Dashboard.

## Notes
- This is a demo. For production:
  - Use a real database (MySQL/Postgres)
  - Secure endpoints (authentication for admin APIs)
  - Use valid error handling and logging
  - Respect WhatsApp messaging policies and 24-hour window / template messages
