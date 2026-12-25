import os, sqlite3, json
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import jwt, JWTError
from passlib.context import CryptContext
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()
DB = os.getenv("DATABASE_PATH", "nexora.db")
JWT_SECRET = os.getenv("JWT_SECRET", "development-only-change-me")
JWT_ALG = "HS256"
OWNER_EMAIL = os.getenv("OWNER_EMAIL", "owner@example.com").lower()
OWNER_PASSWORD = os.getenv("OWNER_PASSWORD", "CHANGE_ME_NOW")
pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2 = OAuth2PasswordBearer(tokenUrl="/auth/login")
app = FastAPI(title="NEXORA PERSONAL AI", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"]
)

def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL)""")
        c.execute("""CREATE TABLE IF NOT EXISTS profile(
            id INTEGER PRIMARY KEY CHECK(id=1), target_type TEXT NOT NULL DEFAULT 'Internship',
            target_role TEXT DEFAULT 'Robotics & Automation Intern', location TEXT DEFAULT 'Coimbatore, Tamil Nadu',
            work_mode TEXT DEFAULT 'Remote or Hybrid', compensation TEXT DEFAULT 'Stipend preferred',
            notes TEXT DEFAULT '')""")
        c.execute("""CREATE TABLE IF NOT EXISTS tasks(
            id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, title TEXT NOT NULL,
            details TEXT DEFAULT '', status TEXT NOT NULL DEFAULT 'Needs review',
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL)""")
        c.execute("""CREATE TABLE IF NOT EXISTS activity(
            id INTEGER PRIMARY KEY AUTOINCREMENT, message TEXT NOT NULL, created_at TEXT NOT NULL)""")
        exists = c.execute("SELECT id FROM users LIMIT 1").fetchone()
        if not exists:
            if OWNER_PASSWORD == "CHANGE_ME_NOW":
                print("WARNING: Set OWNER_PASSWORD in .env before using this app.")
            c.execute("INSERT INTO users(email,password_hash) VALUES(?,?)",
                      (OWNER_EMAIL, pwd.hash(OWNER_PASSWORD)))
        c.execute("INSERT OR IGNORE INTO profile(id) VALUES(1)")
        c.commit()

init_db()

def log(message):
    with db() as c:
        c.execute("INSERT INTO activity(message,created_at) VALUES(?,?)",
                  (message, datetime.now(timezone.utc).isoformat()))
        c.commit()

def current_user(token: str = Depends(oauth2)):
    try:
        data = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALG])
        if data.get("sub") != OWNER_EMAIL:
            raise HTTPException(401, "Unauthorized")
        return data["sub"]
    except JWTError:
        raise HTTPException(401, "Invalid or expired token")

class ProfileIn(BaseModel):
    target_type: str = Field(pattern="^(Internship|Full-time Job|Both|Custom)$")
    target_role: str = Field(min_length=2, max_length=120)
    location: str = Field(max_length=120)
    work_mode: str = Field(max_length=80)
    compensation: str = Field(max_length=100)
    notes: str = Field(default="", max_length=2000)

class TaskIn(BaseModel):
    kind: str = Field(pattern="^(Research|LinkedIn Draft|Resume|Email Draft|Application Preparation|Project|Other)$")
    title: str = Field(min_length=2, max_length=160)
    details: str = Field(default="", max_length=5000)

class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=4000)

@app.get("/")
def health():
    return {"app": "NEXORA PERSONAL AI", "status": "running"}

@app.post("/auth/login")
def login(form: OAuth2PasswordRequestForm = Depends()):
    with db() as c:
        user = c.execute("SELECT * FROM users WHERE email=?", (form.username.lower(),)).fetchone()
    if not user or not pwd.verify(form.password, user["password_hash"]):
        raise HTTPException(401, "Incorrect email or password")
    token = jwt.encode({"sub": user["email"], "exp": datetime.now(timezone.utc)+timedelta(hours=12)}, JWT_SECRET, algorithm=JWT_ALG)
    return {"access_token": token, "token_type": "bearer"}

@app.get("/profile")
def get_profile(user=Depends(current_user)):
    with db() as c:
        row = c.execute("SELECT * FROM profile WHERE id=1").fetchone()
    return dict(row)

@app.put("/profile")
def update_profile(data: ProfileIn, user=Depends(current_user)):
    with db() as c:
        c.execute("""UPDATE profile SET target_type=?,target_role=?,location=?,work_mode=?,compensation=?,notes=? WHERE id=1""",
                  (data.target_type,data.target_role,data.location,data.work_mode,data.compensation,data.notes))
        c.commit()
    log(f"Career target changed to {data.target_type}: {data.target_role}")
    return {"ok": True, "message": "Career preferences updated"}

@app.get("/tasks")
def list_tasks(user=Depends(current_user)):
    with db() as c:
        rows = c.execute("SELECT * FROM tasks ORDER BY id DESC").fetchall()
    return [dict(x) for x in rows]

@app.post("/tasks")
def create_task(data: TaskIn, user=Depends(current_user)):
    now = datetime.now(timezone.utc).isoformat()
    with db() as c:
        cur = c.execute("""INSERT INTO tasks(kind,title,details,status,created_at,updated_at)
            VALUES(?,?,?,'Needs review',?,?)""", (data.kind,data.title,data.details,now,now))
        task_id = cur.lastrowid
        c.commit()
    log(f"Created {data.kind} task: {data.title}")
    return {"id": task_id, "status": "Needs review"}

@app.post("/tasks/{task_id}/approve")
def approve_task(task_id: int, user=Depends(current_user)):
    with db() as c:
        row = c.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
        if not row: raise HTTPException(404, "Task not found")
        if row["status"] != "Needs review": raise HTTPException(400, "Task is not awaiting review")
        c.execute("UPDATE tasks SET status='Approved (not submitted)',updated_at=? WHERE id=?",
                  (datetime.now(timezone.utc).isoformat(),task_id))
        c.commit()
    log(f"Approved task #{task_id}: {row['title']}. No external submission performed.")
    return {"ok": True, "status": "Approved (not submitted)",
            "note": "This starter records approval only. Connect an authorized provider action before external submission."}

@app.post("/tasks/{task_id}/reject")
def reject_task(task_id: int, user=Depends(current_user)):
    with db() as c:
        row = c.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
        if not row: raise HTTPException(404, "Task not found")
        c.execute("UPDATE tasks SET status='Rejected',updated_at=? WHERE id=?",
                  (datetime.now(timezone.utc).isoformat(),task_id))
        c.commit()
    log(f"Rejected task #{task_id}")
    return {"ok": True, "status": "Rejected"}

@app.get("/activity")
def activity(user=Depends(current_user)):
    with db() as c:
        rows = c.execute("SELECT * FROM activity ORDER BY id DESC LIMIT 50").fetchall()
    return [dict(x) for x in rows]

@app.post("/chat")
def chat(data: ChatIn, user=Depends(current_user)):
    with db() as c:
        p = dict(c.execute("SELECT * FROM profile WHERE id=1").fetchone())
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return {"reply": "Your private workspace is ready. Add OPENAI_API_KEY to backend/.env to enable AI-generated replies. You can already update your career target and create approval tasks."}
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        system = ("You are NEXORA PERSONAL AI, a private career and online-work assistant. "
                  "Current user preferences: " + json.dumps(p) +
                  ". Research and draft; never claim to have submitted applications, posted content, or sent messages. "
                  "Ask for approval before any external action. Be concise and practical.")
        result = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL","gpt-4o-mini"),
            messages=[{"role":"system","content":system},{"role":"user","content":data.message}],
            temperature=0.4
        )
        return {"reply": result.choices[0].message.content or ""}
    except Exception as e:
        raise HTTPException(502, "AI provider request failed. Check API key, model and network settings.")

