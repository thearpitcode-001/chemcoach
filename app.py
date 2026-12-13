import os
import secrets
import threading
from collections import defaultdict, deque
from pathlib import Path
from flask import Flask, flash, redirect, render_template_string, request, session, url_for
import ChemCoach

BASE_DIR = Path(__file__).resolve().parent
SECRET_FILE = BASE_DIR / ".chemcoach_session_key"

def load_secret_key():
    configured = os.getenv("FLASK_SECRET_KEY")
    if configured:
        return configured
    try:
        key = SECRET_FILE.read_text(encoding="utf-8").strip()
        if key:
            return key
    except FileNotFoundError:
        pass
    key = secrets.token_hex(32)
    SECRET_FILE.write_text(key, encoding="utf-8")
    try:
        SECRET_FILE.chmod(0o600)
    except OSError:
        pass
    return key

app = Flask(__name__)
app.secret_key = load_secret_key()
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
# Temporary memory only; cleared whenever the process restarts or redeploys.
_conversations = defaultdict(lambda: deque(maxlen=5))
_conversation_lock = threading.Lock()

def get_visitor_id():
    if "visitor_id" not in session:
        session["visitor_id"] = secrets.token_urlsafe(24)
    return session["visitor_id"]

def read_history(visitor_id):
    with _conversation_lock:
        return list(_conversations[visitor_id])

PAGE = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><meta name="theme-color" content="#123c35"><title>ChemCoach AI</title>
<style>
:root{color-scheme:light;--ink:#153a34;--green:#176b55;--line:#d8e5de}*{box-sizing:border-box}body{margin:0;background:#f2f6f2;color:var(--ink);font-family:system-ui,-apple-system,"Segoe UI",sans-serif;min-height:100vh}main{width:min(820px,100%);margin:0 auto;padding:clamp(12px,4vw,28px)}header{padding:18px 4px 12px}.brand{display:flex;align-items:center;gap:16px;flex-wrap:wrap}h1{font-size:clamp(1.5rem,5vw,2rem);margin:0}.creator{font-size:clamp(.76rem,2.6vw,.98rem);font-weight:750;letter-spacing:.025em;color:#176b55;background:#e2eee7;padding:8px 12px;border-radius:999px}header p{margin:7px 0;color:#547068}.card{background:#fff;border:1px solid var(--line);border-radius:18px;padding:clamp(14px,4vw,24px);box-shadow:0 8px 28px #163b3010}label{display:block;font-weight:650;margin:10px 0 6px}input,select,textarea{font:inherit;width:100%;border:1px solid #b9cdc3;border-radius:11px;padding:12px;background:white;color:var(--ink);font-size:16px}button{font:inherit;font-weight:650;border:0;border-radius:11px;background:var(--green);color:#fff;padding:12px 18px;min-height:46px;cursor:pointer}button.secondary{background:#edf2ef;color:var(--ink);border:1px solid var(--line)}.actions{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:12px}.actions form{margin:0}.chat{height:min(54vh,520px);min-height:230px;overflow-y:auto;background:#f7faf8;border:1px solid var(--line);border-radius:14px;padding:12px;margin:16px 0;scroll-behavior:smooth}.bubble{white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.55;padding:11px 13px;border-radius:14px;margin:10px 0;max-width:92%}.student{background:#dcece4;margin-left:auto}.chemcoach{background:#edf3ff;margin-right:auto}.error{background:#fff1ed;color:#823a20;padding:11px 13px;border-radius:10px;margin:12px 0}.ask{display:grid;grid-template-columns:1fr auto;gap:9px;align-items:end}.ask textarea{resize:vertical;min-height:48px;max-height:150px}.hint{color:#667d73;font-size:.9rem;margin:10px 0 0}@media(max-width:520px){main{padding:10px}.card{border-radius:14px}.chat{height:48vh;min-height:210px}.ask{grid-template-columns:1fr}.ask button{width:100%}.actions>*{flex:1}.bubble{max-width:96%}.brand{gap:8px}.creator{border-radius:10px;padding:7px 9px}}
.creator-photo{display:block;width:min(100%,280px);max-height:360px;object-fit:cover;border-radius:14px;margin-top:12px;border:1px solid #d8e5de;box-shadow:0 6px 20px #163b3020}</style></head><body><main><header><div class="brand"><h1>⚗️ ChemCoach AI</h1><span class="creator">THIS MASTERPEICE IS CREATED BY ARPIT GUPTA.</span></div><p>Your Class 12 chemistry learning assistant</p></header><section class="card">
{% if not profile %}<form method="post" action="{{ url_for('profile') }}"><label for="name">Your name</label><input id="name" name="student_name" maxlength="60" required autocomplete="name" placeholder="e.g. Arpit"><label for="chapter">Choose a chapter</label><select id="chapter" name="chapter" required>{% for item in chapters %}<option value="{{ item }}">{{ item }}</option>{% endfor %}</select><div class="actions"><button type="submit">Start learning</button></div></form>
{% else %}<p><strong>{{ profile.name }}</strong> · {{ profile.chapter }}</p><div class="chat" id="chat"><div class="bubble chemcoach"><strong>ChemCoach</strong><br>Hello {{ profile.name }}! Ask me a chemistry question. I’ll remember the last five question-and-answer pairs while the server is running.</div>{% for message in messages %}<div class="bubble {{ message.role }}">{% if message.role == 'chemcoach' %}<strong>ChemCoach</strong><br>{% endif %}{{ message.text }}{% if message.creator %}<img class="creator-photo" src="{{ url_for('static', filename='arpit-gupta.jpg') }}" alt="Arpit Gupta, creator of ChemCoach AI">{% endif %}</div>{% endfor %}</div>
{% for error in get_flashed_messages() %}<div class="error">{{ error }}</div>{% endfor %}<form method="post" action="{{ url_for('ask') }}" class="ask"><textarea name="question" maxlength="3000" required placeholder="Ask your chemistry question..." aria-label="Your chemistry question"></textarea><button type="submit">Send</button></form><p class="hint">This conversation is temporary and will be cleared when the server restarts.</p><div class="actions"><form method="post" action="{{ url_for('clear') }}"><button class="secondary" type="submit">Clear chat</button></form><form method="post" action="{{ url_for('reset_profile') }}"><button class="secondary" type="submit">Change chapter</button></form></div>{% endif %}</section></main><script>const chat=document.getElementById('chat');if(chat)chat.scrollTop=chat.scrollHeight;</script></body></html>'''

@app.get("/")
def home():
    profile_data = {"name": session.get("student_name"), "chapter": session.get("chapter")} if session.get("student_name") and session.get("chapter") else None
    messages = []
    if profile_data:
        for pair in read_history(get_visitor_id()):
            messages.extend([{"role":"student","text":pair["student"]},{"role":"chemcoach","text":pair["chemcoach"],"creator":ChemCoach.is_creator_question(pair["student"])}])
    return render_template_string(PAGE, profile=profile_data, messages=messages, chapters=ChemCoach.CHAPTERS)

@app.post("/profile")
def profile():
    name = request.form.get("student_name", "").strip()[:60]
    chapter = request.form.get("chapter", "")
    if not name or chapter not in ChemCoach.CHAPTERS:
        flash("Please enter your name and select one of the listed chapters.")
        return redirect(url_for("home"))
    session["student_name"], session["chapter"] = name, chapter
    get_visitor_id()
    return redirect(url_for("home"))

@app.post("/ask")
def ask():
    if not session.get("student_name") or session.get("chapter") not in ChemCoach.CHAPTERS:
        return redirect(url_for("home"))
    question = request.form.get("question", "").strip()[:3000]
    if not question:
        return redirect(url_for("home"))
    key = get_visitor_id()
    try:
        if ChemCoach.is_creator_question(question):
            answer = ChemCoach.CREATOR_ANSWER
        else:
            answer = ChemCoach.get_answer(ChemCoach.create_client(), session["student_name"], session["chapter"], read_history(key), question)
        with _conversation_lock:
            _conversations[key].append({"student":question,"chemcoach":answer})
    except Exception as exc:
        app.logger.exception("Gemini request failed")
        if getattr(exc, "code", None) == 429:
            flash("Gemini ki free daily limit poori ho gayi hai (20 requests/day). Limit reset hone ke baad phir try karein, ya Google AI Studio mein quota/billing check karein.")
        else:
            flash("Gemini se abhi jawab nahi aa saka. API key, internet connection, ya Gemini service status check karein.")
    return redirect(url_for("home"))

@app.post("/clear")
def clear():
    if session.get("visitor_id"):
        with _conversation_lock:
            _conversations.pop(session["visitor_id"], None)
    return redirect(url_for("home"))

@app.post("/reset-profile")
def reset_profile():
    session.pop("student_name", None)
    session.pop("chapter", None)
    return redirect(url_for("home"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=False, threaded=True)
