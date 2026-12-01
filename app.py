from __future__ import annotations
import os, sqlite3, json
from datetime import date, datetime, timedelta
from pathlib import Path
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

load_dotenv()
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("EDUPILOT_DB", BASE_DIR / "edupilot.db"))
app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-this-development-key")

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con

def init_db():
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS student (
            id INTEGER PRIMARY KEY CHECK(id=1), name TEXT NOT NULL, college TEXT,
            branch TEXT, year TEXT, career_goal TEXT, daily_target REAL DEFAULT 2,
            reminder_time TEXT DEFAULT '19:00', theme TEXT DEFAULT 'light',
            reminders INTEGER DEFAULT 1, weekly_digest INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS timetable (
            id INTEGER PRIMARY KEY AUTOINCREMENT, day TEXT NOT NULL, subject TEXT NOT NULL,
            start_time TEXT NOT NULL, end_time TEXT NOT NULL, room TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT, subject TEXT NOT NULL,
            attended INTEGER NOT NULL DEFAULT 0, total INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, kind TEXT NOT NULL,
            due_date TEXT, completed INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS milestones (
            id INTEGER PRIMARY KEY AUTOINCREMENT, track TEXT, title TEXT NOT NULL,
            description TEXT, estimated_hours REAL DEFAULT 0, tags TEXT DEFAULT '',
            mastery INTEGER DEFAULT 0, completed INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS study_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT, log_date TEXT NOT NULL, hours REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT, role TEXT NOT NULL, message TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """)
        if not con.execute("SELECT id FROM student WHERE id=1").fetchone():
            con.execute("""INSERT INTO student(id,name,college,branch,year,career_goal,daily_target)
                VALUES(1,?,?,?,?,?,?)""",
                ("Student", "Andhra University", "Information Technology and Computer Applications",
                 "3rd Year", "Web Developer", 2))
        if con.execute("SELECT COUNT(*) FROM timetable").fetchone()[0] == 0:
            con.executemany("""INSERT INTO timetable(day,subject,start_time,end_time,room)
                VALUES(?,?,?,?,?)""", [
                ("Monday","Data Structures & Algorithms","09:00","10:00","Room 201"),
                ("Monday","Database Management Systems","11:00","12:00","Room 304"),
                ("Tuesday","Operating Systems","09:00","10:00","Room 105"),
                ("Wednesday","Java Programming","10:00","11:00","Lab 2"),
            ])
        if con.execute("SELECT COUNT(*) FROM attendance").fetchone()[0] == 0:
            con.executemany("INSERT INTO attendance(subject,attended,total) VALUES(?,?,?)", [
                ("Operating Systems",22,24),("Data Structures & Algorithms",21,24),
                ("Database Management Systems",20,24)])
        if con.execute("SELECT COUNT(*) FROM tasks").fetchone()[0] == 0:
            con.executemany("INSERT INTO tasks(title,kind,due_date,completed) VALUES(?,?,?,?)", [
                ("Java Collections & OOP Assignment","Assignment",(date.today()+timedelta(days=2)).isoformat(),0),
                ("Data Structures Internal Test","Exam",(date.today()+timedelta(days=7)).isoformat(),0),
                ("Mini Project Review","Project",(date.today()+timedelta(days=12)).isoformat(),0)])
        if con.execute("SELECT COUNT(*) FROM milestones").fetchone()[0] == 0:
            milestones = [
                ("Web Developer","HTML5 & Accessibility","Semantic HTML, forms and accessible page structure.",12,"HTML,Accessibility",100,1),
                ("Web Developer","Modern CSS & Tailwind","Responsive layouts, Flexbox, Grid and utility CSS.",18,"CSS,Responsive UI",65,0),
                ("Web Developer","JavaScript & TypeScript","DOM, asynchronous JavaScript and type-safe code.",24,"JavaScript,TypeScript",0,0),
                ("Web Developer","React & Next.js","Components, hooks, routing and full-stack fundamentals.",30,"React,Next.js",0,0),
                ("Web Developer","Backend & APIs","REST APIs, authentication and server-side validation.",24,"Python,APIs",0,0),
                ("Web Developer","Deployment & Portfolio","Git, deployment, testing and portfolio projects.",16,"Git,Deployment",0,0)]
            con.executemany("""INSERT INTO milestones(track,title,description,estimated_hours,tags,mastery,completed)
                VALUES(?,?,?,?,?,?,?)""", milestones)
        if con.execute("SELECT COUNT(*) FROM study_logs").fetchone()[0] == 0:
            values = [1.8,2.2,1.7,2.0,1.5,2.4,1.3]
            for i,h in enumerate(values):
                con.execute("INSERT INTO study_logs(log_date,hours) VALUES(?,?)",
                            ((date.today()-timedelta(days=6-i)).isoformat(),h))

def rows(query, args=()):
    with db() as con:
        return [dict(r) for r in con.execute(query,args).fetchall()]

def one(query, args=()):
    with db() as con:
        r=con.execute(query,args).fetchone()
        return dict(r) if r else None

def dashboard_data():
    student = one("SELECT * FROM student WHERE id=1")
    today_name = date.today().strftime("%A")
    classes = rows("SELECT * FROM timetable WHERE day=? ORDER BY start_time",(today_name,))
    pending = rows("SELECT * FROM tasks WHERE completed=0 ORDER BY due_date")
    attendance = rows("SELECT *, CASE WHEN total>0 THEN ROUND(attended*100.0/total) ELSE 0 END AS percentage FROM attendance")
    all_classes = rows("SELECT * FROM timetable WHERE day=? ORDER BY start_time",(today_name,))
    # The student's planning window is 08:00-21:00; gaps are computed from today's classes.
    cursor = 8*60
    end_window = 21*60
    free=[]
    for c in all_classes:
        start=int(c["start_time"][:2])*60+int(c["start_time"][3:])
        end=int(c["end_time"][:2])*60+int(c["end_time"][3:])
        if start>cursor: free.append({"start":f"{cursor//60:02d}:{cursor%60:02d}","end":f"{start//60:02d}:{start%60:02d}"})
        cursor=max(cursor,end)
    if cursor<end_window: free.append({"start":f"{cursor//60:02d}:{cursor%60:02d}","end":f"{end_window//60:02d}:{end_window%60:02d}"})
    week=rows("SELECT log_date,hours FROM study_logs WHERE log_date>=? ORDER BY log_date",
              ((date.today()-timedelta(days=6)).isoformat(),))
    milestones=rows("SELECT * FROM milestones")
    overall=round(sum(m["mastery"] for m in milestones)/len(milestones)) if milestones else 0
    completed=sum(t["completed"] for t in rows("SELECT completed FROM tasks"))
    total_tasks=len(rows("SELECT id FROM tasks"))
    week_hours=round(sum(x["hours"] for x in week),1)
    consistency=min(100,round(week_hours/(student["daily_target"]*7)*100)) if student["daily_target"] else 0
    return {"student":student,"today":today_name,"classes":classes,"pending":pending,
            "attendance":attendance,"free_slots":free,"week":week,"milestones":milestones,
            "overall":overall,"week_hours":week_hours,"consistency":consistency,
            "completed_tasks":completed,"total_tasks":total_tasks}

@app.route("/")
def index():
    return render_template("index.html")

@app.get("/api/dashboard")
def api_dashboard():
    return jsonify(dashboard_data())

@app.get("/api/setup")
def get_setup():
    return jsonify({"student":one("SELECT * FROM student WHERE id=1"),
        "timetable":rows("SELECT * FROM timetable ORDER BY day,start_time"),
        "attendance":rows("SELECT * FROM attendance"),
        "tasks":rows("SELECT * FROM tasks ORDER BY due_date")})

@app.post("/api/profile")
def save_profile():
    d=request.get_json(force=True)
    with db() as con:
        con.execute("""UPDATE student SET name=?,college=?,branch=?,year=?,career_goal=?,daily_target=?,
            reminder_time=?,theme=?,reminders=?,weekly_digest=? WHERE id=1""",
            (d.get("name","Student"),d.get("college",""),d.get("branch",""),d.get("year",""),
             d.get("career_goal","Web Developer"),float(d.get("daily_target",2)),
             d.get("reminder_time","19:00"),d.get("theme","light"),
             int(bool(d.get("reminders",True))),int(bool(d.get("weekly_digest",True)))))
    return jsonify({"ok":True})

@app.post("/api/timetable")
def add_timetable():
    d=request.get_json(force=True)
    if not all(d.get(k) for k in ("day","subject","start_time","end_time")):
        return jsonify({"error":"Please complete all required timetable fields."}),400
    if d["start_time"] >= d["end_time"]:
        return jsonify({"error":"End time must be later than start time."}),400
    with db() as con:
        con.execute("INSERT INTO timetable(day,subject,start_time,end_time,room) VALUES(?,?,?,?,?)",
                    (d["day"],d["subject"],d["start_time"],d["end_time"],d.get("room","")))
    return jsonify({"ok":True})

@app.post("/api/attendance")
def add_attendance():
    d=request.get_json(force=True)
    if not d.get("subject"): return jsonify({"error":"Subject is required."}),400
    attended=int(d.get("attended",0)); total=int(d.get("total",0))
    if attended<0 or total<0 or attended>total: return jsonify({"error":"Attendance values are invalid."}),400
    with db() as con:
        con.execute("INSERT INTO attendance(subject,attended,total) VALUES(?,?,?)",(d["subject"],attended,total))
    return jsonify({"ok":True})

@app.post("/api/tasks")
def add_task():
    d=request.get_json(force=True)
    if not d.get("title"): return jsonify({"error":"Task title is required."}),400
    with db() as con:
        con.execute("INSERT INTO tasks(title,kind,due_date) VALUES(?,?,?)",
                    (d["title"],d.get("kind","Assignment"),d.get("due_date") or None))
    return jsonify({"ok":True})

@app.patch("/api/tasks/<int:item_id>")
def toggle_task(item_id):
    with db() as con:
        con.execute("UPDATE tasks SET completed=CASE completed WHEN 0 THEN 1 ELSE 0 END WHERE id=?",(item_id,))
    return jsonify({"ok":True})

@app.patch("/api/milestones/<int:item_id>")
def update_milestone(item_id):
    d=request.get_json(force=True); mastery=max(0,min(100,int(d.get("mastery",0))))
    with db() as con:
        con.execute("UPDATE milestones SET mastery=?,completed=? WHERE id=?",
                    (mastery,int(mastery==100),item_id))
    return jsonify({"ok":True})

@app.post("/api/study")
def log_study():
    d=request.get_json(force=True); hours=float(d.get("hours",0))
    if hours<=0 or hours>24: return jsonify({"error":"Enter study hours between 0 and 24."}),400
    with db() as con:
        con.execute("INSERT INTO study_logs(log_date,hours) VALUES(?,?)",(date.today().isoformat(),hours))
    return jsonify({"ok":True})

def local_mentor_reply(message):
    m=message.lower()
    if any(x in m for x in ["dsa","data structure","algorithm"]):
        return "For DSA, follow a steady sequence: arrays and strings, hashing, two pointers, stacks and queues, binary search, trees, graphs, and dynamic programming. Solve a few problems consistently, write down the pattern, and revisit mistakes after two days. Tell me your current topic and I can create a focused practice set."
    if any(x in m for x in ["attendance","bunk"]):
        return "Check each subject's attended/total count before deciding to miss a class. EduPilot's attendance percentage is a planning estimate based on the values you enter, not an official university record. Prioritise subjects that are close to your required attendance threshold."
    if any(x in m for x in ["resume","career","job","placement","web developer"]):
        return "For a web developer path, build evidence in stages: HTML/CSS fundamentals, JavaScript, React, backend APIs, databases, Git and deployment. Aim to complete one polished project at each stage and document the problem, features, screenshots and live demo."
    if any(x in m for x in ["plan","today","study"]):
        data=dashboard_data()
        task=data["pending"][0]["title"] if data["pending"] else "your highest-priority learning milestone"
        slot=data["free_slots"][0] if data["free_slots"] else None
        when=f" Use your first available window ({slot['start']}–{slot['end']}) for focused work." if slot else ""
        return f"Today's suggested priority is {task}.{when} Then spend one focused session on your career roadmap and finish by recording your study hours. Keep the plan realistic and take short breaks."
    return "I can help with study planning, DSA practice, academic concepts, project ideas and career preparation. Share your subject, deadline or career goal and I'll break it into manageable steps."

@app.post("/api/chat")
def chat():
    d=request.get_json(force=True); message=(d.get("message") or "").strip()
    if not message: return jsonify({"error":"Please enter a message."}),400
    reply=local_mentor_reply(message)
    # Optional Gemini integration; key stays on the server and the app works without it.
    key=os.getenv("GEMINI_API_KEY")
    if key:
        try:
            import requests
            model=os.getenv("GEMINI_MODEL","gemini-2.5-flash")
            url=f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
            prompt=("You are EduPilot, a supportive academic and career mentor. Give concise, "
                    "practical and safe advice. Do not invent a student's records. User asks: "+message)
            response=requests.post(url,json={"contents":[{"parts":[{"text":prompt}]}]},
                                   timeout=15)
            response.raise_for_status()
            reply=response.json()["candidates"][0]["content"]["parts"][0]["text"]
        except Exception:
            pass  # fallback mentor keeps core functionality available
    with db() as con:
        con.execute("INSERT INTO chat_messages(role,message) VALUES('user',?)",(message,))
        con.execute("INSERT INTO chat_messages(role,message) VALUES('assistant',?)",(reply,))
    return jsonify({"reply":reply})

@app.get("/api/chat/history")
def chat_history():
    return jsonify(rows("SELECT role,message,created_at FROM chat_messages ORDER BY id DESC LIMIT 30"))

@app.post("/api/reset-demo")
def reset_demo():
    with db() as con:
        for table in ("timetable","attendance","tasks","milestones","study_logs","chat_messages"):
            con.execute(f"DELETE FROM {table}")
    init_db()
    return jsonify({"ok":True})

if __name__ == "__main__":
    init_db()
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", 5000)),
        debug=False
    )
