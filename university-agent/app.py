from flask import Flask, render_template, request, jsonify, session
from agent import ask_agent
from dotenv import load_dotenv
import os
import secrets

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv(
    "FLASK_SECRET_KEY",
    "development-key-change-me"
)

# Simple in-memory conversation storage.
# Fine for a local workshop; not intended for production.
conversations = {}

# One deliberate decision here: each mode has its own conversation history. 
# That avoids confusing Gemma by carrying tool-call messages from one architecture into another.

# The in-memory dictionary is suitable for a single-process workshop demonstration. 
# It will lose conversations when Flask restarts, and isn't suitable for a multi-worker deployment.

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():

    data = request.get_json(silent=True) or {}

    message = str(data.get("message", "")).strip()
    mode = data.get("mode", "functions")

    if not message:
        return jsonify({"error": "Please enter a question."}), 400

    if mode not in ("functions", "sql"):
        return jsonify({"error": "Invalid agent mode."}), 400

    # Give each browser session its own conversation ID.
    if "conversation_id" not in session:
        session["conversation_id"] = secrets.token_urlsafe(16)

    conversation_id = session["conversation_id"]

    # Keep separate conversation histories for each mode.
    if conversation_id not in conversations:
        conversations[conversation_id] = {
            "functions": None,
            "sql": None
        }

    messages = conversations[conversation_id][mode]

    try:
        answer, messages = ask_agent(
            prompt=message,
            mode=mode,
            messages=messages
        )

        conversations[conversation_id][mode] = messages

        return jsonify({
            "answer": answer,
            "mode": mode
        })

    except Exception as error:
        app.logger.exception("Agent error")
        return jsonify({
            "error": "Sorry, something went wrong while processing your question:" + str(error)
        }), 500


@app.route("/reset", methods=["POST"])
def reset():

    conversation_id = session.get("conversation_id")

    if conversation_id in conversations:
        conversations[conversation_id] = {
            "functions": None,
            "sql": None
        }

    return jsonify({"success": True})


if __name__ == "__main__":
    app.run(debug=True)