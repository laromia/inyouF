from fastapi import FastAPI
from pydantic import BaseModel
import oracledb
import requests

app = FastAPI()

# ----------------------------
# Oracle Database Connection
# ----------------------------
connection = oracledb.connect(
    user="SYSTEM",
    password="your_password",
    dsn="localhost/XE"
)

# ----------------------------
# BODY MODELS
# ----------------------------
class ChatData(BaseModel):
    user_id: int
    messages: list

# ----------------------------
# /api/analyze
# ----------------------------
@app.post("/api/analyze")
def analyze_personality(data: ChatData):
    user_id = data.user_id
    messages = data.messages

    # 1) Send chat to AI (GROQ)
    groq_key = "YOUR_GROQ_API_KEY"
    ai = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {groq_key}"},
        json={
            "model": "mixtral-8x7b-32768",
            "messages": [
                {"role": "system", "content": "Analyze the user's personality and generate a modern profile."},
                {"role": "user", "content": str(messages)}
            ]
        }
    )

    personality_result = ai.json()["choices"][0]["message"]["content"]

    # 2) Save into Oracle
    cursor = connection.cursor()
    cursor.execute("""
        INSERT INTO USER_PERSONALITY (USER_ID, ANALYSIS_TEXT)
        VALUES (:id, :txt)
    """, [user_id, personality_result])
    
    connection.commit()

    return {
        "status": "ok",
        "user_id": user_id,
        "personality": personality_result
    }


# ----------------------------
# /profile/{userId}
# ----------------------------
@app.get("/profile/{userId}")
def get_profile(userId: int):
    cursor = connection.cursor()
    cursor.execute("""
        SELECT ANALYSIS_TEXT 
        FROM USER_PERSONALITY 
        WHERE USER_ID = :id
    """, [userId])

    row = cursor.fetchone()

    if row is None:
        return {"error": "Profile not found"}

    return {
        "user_id": userId,
        "profile_text": row[0]
    }
