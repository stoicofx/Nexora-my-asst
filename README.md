# NEXORA PERSONAL AI

A private, single-owner career and online-work assistant starter for web and Android (installable PWA).

## What it does now
- Private owner login (first-run setup)
- Switchable career target: Internship / Full-time Job / Both / Custom
- Store target role, location, work mode, stipend/salary preference and constraints
- Create research, LinkedIn draft, resume, email and application-preparation tasks
- Approval queue and audit log
- Optional OpenAI-powered chat and task drafting
- Responsive web interface; installable on Android as a PWA

## Important boundaries
This starter does **not** scrape private accounts, bypass CAPTCHAs, or pretend an application/post was submitted.
It prepares work and queues it for your review. Real LinkedIn publishing, email sending and application submission need supported APIs/account connections and explicit approval. The current "approve" action marks a prepared task as approved in the local app; it does not submit it externally.

## Requirements
- Python 3.11+
- Node.js 20+
- An OpenAI API key (optional; app works in local task mode without it)

## Run backend
```bash
cd backend
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Set OWNER_EMAIL, OWNER_PASSWORD, and optionally OPENAI_API_KEY in .env
uvicorn app:app --reload
```
Backend: http://127.0.0.1:8000

## Run frontend
Open a second terminal:
```bash
cd frontend
npm install
npm run dev
```
Open the URL printed by Vite (usually http://localhost:5173).

Set `VITE_API_URL=http://127.0.0.1:8000` in `frontend/.env` if needed.

## Android
For local testing, open the frontend URL on your Android browser while the phone and development computer share a network, using the computer's LAN IP. For a production installable PWA, deploy the frontend over HTTPS and use Chrome > menu > Install app / Add to Home screen.
For a Play Store APK, wrap the deployed web app with Capacitor in a later release.

## First login
The backend creates the owner account from `OWNER_EMAIL` and `OWNER_PASSWORD` on startup if no owner exists. Change the example password before exposing the app to the internet.

## Security before deployment
- Use HTTPS.
- Set a long unique owner password.
- Keep `.env` and API keys out of GitHub.
- Use a managed database and secret manager for production.
- Add rate limiting, backups, CSRF/origin controls and account recovery before public hosting.
- Do not store LinkedIn/email passwords in this app.

## Project layout
```text
nexora_personal_ai/
  backend/
    app.py
    requirements.txt
    .env.example
  frontend/
    index.html
    package.json
    vite.config.js
    public/manifest.webmanifest
    src/main.jsx
    src/App.jsx
    src/style.css
```
