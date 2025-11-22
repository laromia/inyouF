# app.py
from flask import Flask, request, jsonify
from flask_cors import CORS
import oracledb
from datetime import datetime
import random
import os
import json
import traceback
import requests
from dotenv import load_dotenv

# -------------- CONFIG --------------
load_dotenv()

# Oracle credentials / DSN
ORACLE_USER = os.getenv("ORACLE_USER", "chatapp")
ORACLE_PASSWORD = os.getenv("ORACLE_PASSWORD", "ChatApp2025")
ORACLE_DSN = os.getenv("ORACLE_DSN", "localhost:1521/XE")

# Groq config (set via .env)
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
# If you have a specific Groq endpoint, set GROQ_API_URL, otherwise keep default.
GROQ_API_URL = os.getenv("GROQ_API_URL", "https://api.groq.ai/v1/complete")
# Default Groq model for MBTI analysis (change if you prefer another model)
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama3-70b-8192")

# Uploaded file path (you provided an image). Kept here for debugging / optional use.
UPLOADED_FILE_PATH = "/mnt/data/1262a608-36e2-47d5-9d55-978117a34427.png"

# -------------- FLASK APP --------------
app = Flask(__name__)
CORS(app, origins=["http://localhost:3000"])

# -------------- Oracle client init (optional) --------------
try:
    # Adjust lib_dir to your instantclient installation if needed
    oracledb.init_oracle_client(lib_dir=r"C:\instantclient\instantclient_23_9")
    oracle_available = True
    print("✅ Oracle client initialized")
except Exception as e:
    print(f"⚠️ Oracle client init failed: {e}")
    oracle_available = False

def get_connection():
    if not oracle_available:
        raise Exception("Oracle client not available")
    return oracledb.connect(user=ORACLE_USER, password=ORACLE_PASSWORD, dsn=ORACLE_DSN)

# -------------- In-memory session store --------------
# Simple temporary sessions mapping user_id -> session data
user_sessions = {}

# Simple chat questionnaire
CHAT_QUESTIONS = [
    {"id": "name", "question": "What should I call you?", "type": "text"},
    {"id": "age", "question": "How old are you?", "type": "number"},
    {"id": "hobby", "question": "Your favorite hobby?", "type": "text"},
    {"id": "social", "question": "Rate your social energy 1-10", "type": "scale"},
    {"id": "adventure", "question": "Rate your adventurousness 1-10", "type": "scale"},
    {"id": "emotions", "question": "How calm are you 1-10?", "type": "scale"},
    {"id": "cooperation", "question": "How team-oriented are you 1-10?", "type": "scale"},
    {"id": "organization", "question": "How organized are you 1-10?", "type": "scale"}
]

# -------------- Utilities: Groq call (MBTI analysis) --------------
def check_groq_key():
    if not GROQ_API_KEY:
        print("❌ GROQ API key not configured")
        return False
    return True

def ask_groq_for_mbti(prompt_text):
    """
    Sends prompt_text to Groq and expects a pure JSON response like:
    {
      "mbti": "INTJ",
      "description": "Two or three sentences summarizing personality",
      "confidence": 0.87,
      "interests": "Technology, Science"
    }
    NOTE: Adjust GROQ_API_URL if your Groq endpoint differs.
    """
    try:
        if not check_groq_key():
            return None

        headers = {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json"
        }
        # This request shape may need to be tweaked to fit your Groq endpoint.
        # Many APIs accept {"model": "...", "prompt": "...", "max_tokens": ...}
        payload = {
            "model": GROQ_MODEL,
            "prompt": prompt_text,
            "max_tokens": 400,
            "temperature": 0.7,
            # You may add other params here per Groq's API.
        }

        resp = requests.post(GROQ_API_URL, headers=headers, json=payload, timeout=30)
        resp.raise_for_status()
        data = resp.json()

        # Attempt to extract the completion text. APIs vary in response shape.
        # Try common patterns:
        completion_text = None
        if isinstance(data, dict):
            # common field 'output' or 'choices'
            if "output" in data and isinstance(data["output"], str):
                completion_text = data["output"]
            elif "choices" in data and isinstance(data["choices"], list) and len(data["choices"])>0:
                # try typical shape
                c0 = data["choices"][0]
                # check common nested fields
                if isinstance(c0, dict):
                    completion_text = c0.get("text") or c0.get("message") or c0.get("output") or None
                    # some providers put final text in c0['message']['content']
                    if not completion_text and c0.get("message") and isinstance(c0["message"], dict):
                        completion_text = c0["message"].get("content")
            # fallback: maybe data itself is the JSON we expect
            if completion_text is None:
                # If the API returned the desired JSON directly:
                if "mbti" in data:
                    return data
        # If we did find a completion text, try to parse JSON from it
        if completion_text:
            # Normalize and extract first JSON object
            text = completion_text.strip()
            # Sometimes the model returns code fences or extra text - try to extract the JSON substring
            # Find first '{' and last '}' to attempt parsing
            try:
                start = text.index('{')
                end = text.rindex('}') + 1
                json_str = text[start:end]
                parsed = json.loads(json_str)
                return parsed
            except Exception:
                # final fallback: attempt direct parse
                try:
                    return json.loads(text)
                except Exception as e:
                    print("❌ Could not parse Groq response as JSON:", e)
                    return None
        print("❌ Groq response did not contain expected fields or text")
        return None

    except Exception as e:
        print("❌ Groq request failed:", e)
        return None

# -------------- Personality analysis orchestration --------------
def analyze_personality_with_ai(answers, user_id=None):
    """
    Build a prompt based on answers and call Groq to get MBTI JSON.
    If Groq fails, fallback to a simple MBTI heuristic.
    """
    print("🎭 Starting personality analysis (MBTI)")

    # Build prompt for Groq
    prompt = (
        "You are an assistant that determines MBTI personality type based on brief user answers.\n"
        "Return ONLY valid JSON (no text) in this exact format:\n"
        '{ "mbti": "INTJ", "description": "Two-sentence description.", "confidence": 0.87, "interests": "list" }\n'
        "\nUser answers:\n"
    )
    for q in CHAT_QUESTIONS:
        pid = q["id"]
        prompt += f"- {q['question']}: {answers.get(pid, '')}\n"

    # Optionally provide the uploaded file path to Groq (if you want Groq to consider uploads)
    prompt += f"\n(Uploaded file path for context: {UPLOADED_FILE_PATH})\n"
    prompt += "\nAnalyze and return MBTI JSON."

    groq_result = ask_groq_for_mbti(prompt)
    if groq_result and "mbti" in groq_result:
        # Normalize MBTI code
        mbti = str(groq_result.get("mbti")).upper().strip()
        description = groq_result.get("description", "")
        confidence = float(groq_result.get("confidence", 0.0) or 0.0)
        interests = groq_result.get("interests", "")
        return {
            "type_personnalite": mbti,
            "description": description,
            "interets": interests,
            "score": int(round(confidence * 100))
        }
    else:
        print("🔄 Groq failed or returned invalid result — using fallback heuristic")
        return create_fallback_mbti(answers)

def create_fallback_mbti(answers):
    """
    Simple heuristic fallback to choose an MBTI-like type.
    This is crude — only used when Groq isn't available.
    """
    social = int(answers.get("social", 5) or 5)
    adventure = int(answers.get("adventure", 5) or 5)
    emotions = int(answers.get("emotions", 5) or 5)
    cooperation = int(answers.get("cooperation", 5) or 5)
    organization = int(answers.get("organization", 5) or 5)

    # Build MBTI letters
    # E/I
    e_i = "E" if social >= 6 else "I"
    # S/N - adventurous => N
    s_n = "N" if adventure >= 6 else "S"
    # T/F - emotions lower -> T, higher -> F
    t_f = "F" if emotions >= 6 else "T"
    # J/P - organization higher -> J
    j_p = "J" if organization >= 6 else "P"

    mbti = f"{e_i}{s_n}{t_f}{j_p}"
    desc = f"Fallback MBTI: {mbti} based on quick heuristics."
    score = int((social + adventure + (10 - emotions) + cooperation + organization) / 5 * 10)  # crude %
    return {
        "type_personnalite": mbti,
        "description": desc,
        "interets": answers.get("hobby", ""),
        "score": min(max(score, 10), 99)
    }

# -------------- Database saving (FIXED VERSION) --------------
def ensure_personality_type(cursor, mbti_code, description=""):
    """
    Make sure PERSONALITY_TYPES contains mbti_code; return its PERSONALITY_ID.
    """
    try:
        # Try to find existing
        cursor.execute("SELECT PERSONALITY_ID FROM PERSONALITY_TYPES WHERE TYPE_CODE = :1", [mbti_code])
        row = cursor.fetchone()
        if row:
            return int(row[0])

        # Insert a new personality type
        try:
            cursor.execute("SELECT PERSONALITY_TYPES_SEQ.NEXTVAL FROM DUAL")
            new_id = int(cursor.fetchone()[0])
        except Exception:
            cursor.execute("SELECT NVL(MAX(PERSONALITY_ID),0) + 1 FROM PERSONALITY_TYPES")
            new_id = int(cursor.fetchone()[0])

        cursor.execute(
            "INSERT INTO PERSONALITY_TYPES (PERSONALITY_ID, TYPE_CODE, DESCRIPTION) VALUES (:1, :2, :3)",
            [new_id, mbti_code, description]
        )
        return new_id
    except Exception as e:
        print("⚠️ ensure_personality_type error:", e)
        raise

def save_profile_to_db(user_id, answers, profile):
    """
    Save user profile to database.
    """
    try:
        if not oracle_available:
            print("⏭️ Skipping DB save - Oracle not available")
            return

        conn = get_connection()
        cursor = conn.cursor()

        # Check if user exists in USERS table - if not, we can't create due to PASSWORD_HASH requirement
        cursor.execute("SELECT USER_ID FROM USERS WHERE USER_ID = :1", [user_id])
        if not cursor.fetchone():
            print(f"⚠️ User {user_id} does not exist in USERS table. Cannot create due to PASSWORD_HASH constraint.")
            cursor.close()
            conn.close()
            return

        # Ensure personality type exists
        mbti_code = profile.get("type_personnalite", "UNKNOWN")
        description = profile.get("description", "")
        personality_id = ensure_personality_type(cursor, mbti_code, description)

        # Compute a new USER_PERSONALITY_ID
        try:
            cursor.execute("SELECT USER_PERSONALITY_SEQ.NEXTVAL FROM DUAL")
            up_id = int(cursor.fetchone()[0])
        except Exception:
            cursor.execute("SELECT NVL(MAX(USER_PERSONALITY_ID),0) + 1 FROM USER_PERSONALITY")
            up_id = int(cursor.fetchone()[0])

        analysis_score = int(profile.get("score", 0))

        cursor.execute(
            """INSERT INTO USER_PERSONALITY (
                USER_PERSONALITY_ID, USER_ID, PERSONALITY_ID, ANALYSIS_SCORE, CREATED_AT
            ) VALUES (
                :1, :2, :3, :4, SYSDATE
            )""",
            [up_id, user_id, personality_id, analysis_score]
        )

        conn.commit()
        cursor.close()
        conn.close()
        print(f"💾 Saved USER_PERSONALITY for user {user_id} (type {mbti_code}, id {personality_id})")

    except Exception as e:
        print("⚠️ Database save_profile_to_db failed:", e)

# -------------- Save messages and sessions to DB (FIXED VERSION) --------------
def save_chat_session_db(session_id, user_id):
    """
    Insert a row into CHATBOT_SESSIONS.
    """
    try:
        if not oracle_available:
            return
        conn = get_connection()
        cursor = conn.cursor()

        # If session id already exists, skip
        cursor.execute("SELECT SESSION_ID FROM CHATBOT_SESSIONS WHERE SESSION_ID = :1", [session_id])
        if cursor.fetchone():
            cursor.close()
            conn.close()
            return

        cursor.execute(
            "INSERT INTO CHATBOT_SESSIONS (SESSION_ID, USER_ID, STARTED_AT) VALUES (:1, :2, SYSDATE)",
            [session_id, user_id]
        )
        conn.commit()
        cursor.close()
        conn.close()
        print(f"💾 Created CHATBOT_SESSIONS row for session {session_id}")
    except Exception as e:
        print("⚠️ save_chat_session_db failed:", e)

def save_chat_message_db(message_id, session_id, sender_type, message_text):
    """
    Insert a row into CHATBOT_MESSAGES.
    """
    try:
        if not oracle_available:
            return
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """INSERT INTO CHATBOT_MESSAGES (MESSAGE_ID, SESSION_ID, SENDER_TYPE, MESSAGE_TEXT, CREATED_AT)
               VALUES (:1, :2, :3, :4, SYSDATE)""",
            [message_id, session_id, sender_type, message_text]
        )
        conn.commit()
        cursor.close()
        conn.close()
        print(f"💾 Inserted CHATBOT_MESSAGES id={message_id}")
    except Exception as e:
        print("⚠️ save_chat_message_db failed:", e)

# -------------- Endpoints --------------
@app.route("/start_chat", methods=["POST"])
def start_chat():
    try:
        print("🚀 Starting new chat session")
        # Create unique session id
        user_id = random.randint(1000, 9999)
        session_id = random.randint(100000, 999999)

        user_sessions[user_id] = {
            "session_id": session_id,
            "current_question": 0,
            "answers": {},
            "completed": False,
            "created_at": datetime.now().isoformat()
        }

        # Optionally save session to DB (non-fatal)
        try:
            save_chat_session_db(session_id, user_id)
        except Exception as e:
            print("⚠️ save_chat_session_db non-critical error:", e)

        first_question = CHAT_QUESTIONS[0]
        return jsonify({
            "user_id": user_id,
            "session_id": session_id,
            "first_question": first_question["question"],
            "finished": False
        })
    except Exception as e:
        print("❌ Error in start_chat:", e)
        return jsonify({"error": str(e)}), 500

@app.route("/answer", methods=["POST"])
def chat_answer():
    try:
        data = request.get_json()
        user_id = data.get("user_id")
        user_answer = data.get("user_answer", "")
        sender_type = "USER"

        if user_id is None:
            return jsonify({"error": "user_id is required"}), 400
        if user_id not in user_sessions:
            return jsonify({"error": "Session not found. Start a new chat."}), 400

        session = user_sessions[user_id]
        current_q_index = session["current_question"]
        session_id = session.get("session_id")

        # Persist user message to CHATBOT_MESSAGES (non-fatal)
        try:
            message_id = random.randint(1000000, 9999999)
            save_chat_message_db(message_id, session_id, "USER", user_answer)
        except Exception as e:
            print("⚠️ Could not save user message:", e)

        # Store answer
        if current_q_index < len(CHAT_QUESTIONS):
            q = CHAT_QUESTIONS[current_q_index]
            session["answers"][q["id"]] = user_answer
            session["current_question"] += 1

        # If finished ask AI to analyze
        if session["current_question"] >= len(CHAT_QUESTIONS):
            session["completed"] = True
            print("🎯 All questions completed, starting analysis")
            profile = analyze_personality_with_ai(session["answers"], user_id=user_id)

            # Save AI message (analysis summary) to messages table
            try:
                ai_message_text = json.dumps(profile)
                ai_message_id = random.randint(1000000, 9999999)
                save_chat_message_db(ai_message_id, session_id, "AI", ai_message_text)
            except Exception as e:
                print("⚠️ Could not save AI message:", e)

            # Try to save profile to DB (non-fatal)
            try:
                save_profile_to_db(user_id, session["answers"], profile)
            except Exception as e:
                print("⚠️ Non-critical DB profile save failed:", e)

            return jsonify({
                "finished": True,
                "user_id": user_id,
                "profile": profile,
                "message": "Personality analysis complete"
            })

        # Else return next question
        next_q = CHAT_QUESTIONS[session["current_question"]]
        return jsonify({
            "finished": False,
            "next_question": next_q["question"],
            "user_id": user_id
        })

    except Exception as e:
        print("❌ CRITICAL ERROR in chat_answer:", e)
        print(traceback.format_exc())
        return jsonify({"error": "Analysis failed", "details": str(e)}), 500

# Profile retrieval endpoint: fetch most recent user personality
@app.route("/profile/<int:user_id>", methods=["GET"])
def get_profile(user_id):
    try:
        print(f"📋 Fetching profile for user {user_id}")

        # If session in memory and completed, return it
        if user_id in user_sessions and user_sessions[user_id].get("completed"):
            session = user_sessions[user_id]
            # Store the profile in session for retrieval
            if "profile" not in session:
                # If profile not stored, analyze again
                profile = analyze_personality_with_ai(session["answers"], user_id=user_id)
                session["profile"] = profile
            else:
                profile = session["profile"]
                
            return jsonify({
                "from": "session",
                "profile": profile
            })

        # Otherwise fetch from DB
        if not oracle_available:
            return jsonify({"error": "Oracle not available and session not found"}), 404

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT up.USER_PERSONALITY_ID, pt.TYPE_CODE, pt.DESCRIPTION, up.ANALYSIS_SCORE, up.CREATED_AT
            FROM USER_PERSONALITY up
            JOIN PERSONALITY_TYPES pt ON up.PERSONALITY_ID = pt.PERSONALITY_ID
            WHERE up.USER_ID = :1
            ORDER BY up.CREATED_AT DESC
        """, [user_id])
        row = cursor.fetchone()
        cursor.close()
        conn.close()
        if not row:
            return jsonify({"error": "No profile found"}), 404

        profile = {
            "user_personality_id": int(row[0]),
            "type_personnalite": row[1],
            "description": row[2],
            "score": int(row[3]) if row[3] is not None else None,
            "created_at": row[4].isoformat() if isinstance(row[4], datetime) else str(row[4])
        }
        return jsonify({"from": "db", "profile": profile})

    except Exception as e:
        print("❌ Error in get_profile:", e)
        return jsonify({"error": str(e)}), 500

@app.route("/debug/sessions", methods=["GET"])
def debug_sessions():
    return jsonify({
        "active_sessions": len(user_sessions),
        "sessions": list(user_sessions.keys()),
        "oracle_available": oracle_available,
        "groq_available": bool(GROQ_API_KEY)
    })

@app.route("/test", methods=["GET"])
def test_endpoint():
    return jsonify({"status": "OK", "message": "Flask server is working!"})

if __name__ == "__main__":
    print("🚀 Flask server starting...")
    print("🔑 Groq available:", bool(GROQ_API_KEY))
    print("🗄️ Oracle available:", oracle_available)
    print("✅ Server ready! Running on http://127.0.0.1:5000")
    app.run(debug=True, host="127.0.0.1", port=5000)