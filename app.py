import os
from flask import Flask, request, jsonify, render_template, session
from parser import parse_bin_log, summarize_for_llm
from ollama_client import analyze_log, chat_with_log, check_status

app = Flask(__name__)
app.secret_key = "intelligent_flight_analyzer_2024_secret"
UPLOAD_FOLDER  = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/status")
def status():
    return jsonify(check_status())


@app.route("/upload", methods=["POST"])
def upload():
    if "logfile" not in request.files:
        return jsonify({"error": "No file received. Please select a .bin log file."}), 400

    file = request.files["logfile"]
    if not file.filename.endswith(".bin"):
        return jsonify({"error": "Invalid file type. Only ArduPilot .bin log files are supported."}), 400

    filepath = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(filepath)

    print(f"[APP] Parsing: {file.filename}")
    raw_data    = parse_bin_log(filepath)
    log_summary = summarize_for_llm(raw_data)
    print(f"[APP] Summary: {len(log_summary)} characters")

    session["log_summary"]  = log_summary
    session["chat_history"] = []
    session["filename"]     = file.filename

    print("[APP] Sending to AI for analysis...")
    analysis = analyze_log(log_summary)

    session["chat_history"] = [{"role": "assistant", "content": analysis}]

    try:
        os.remove(filepath)
    except:
        pass

    stats = {
        "gps_records":  len(raw_data["GPS"]),
        "att_records":  len(raw_data["ATT"]),
        "bat_records":  len(raw_data["BAT"]),
        "error_count":  len(raw_data["ERR"]),
        "mode_changes": len(raw_data["MODE"]),
        "msg_count":    len(raw_data["MSG"]),
        "vibe_records": len(raw_data["VIBE"]),
    }

    return jsonify({
        "analysis": analysis,
        "filename": file.filename,
        "stats":    stats,
    })


@app.route("/chat", methods=["POST"])
def chat():
    body        = request.get_json()
    user_msg    = body.get("message", "").strip()
    log_summary = session.get("log_summary", "")
    history     = session.get("chat_history", [])

    if not user_msg:
        return jsonify({"error": "Empty message"}), 400
    if not log_summary:
        return jsonify({"reply": "Please upload a flight log first before asking questions."})

    history.append({"role": "user", "content": user_msg})
    reply = chat_with_log(log_summary, history[:-1], user_msg)
    history.append({"role": "assistant", "content": reply})
    session["chat_history"] = history

    return jsonify({"reply": reply})


if __name__ == "__main__":
    print("\n" + "=" * 55)
    print("  🚁  Intelligent Flight Log Analyzer")
    print("       Recommendation Generator")
    print("=" * 55)
    s = check_status()
    if not s["running"]:
        print("  ⚠️  WARNING: AI engine is NOT running!")
        print("     Start it with:  ollama serve")
    elif not s["model_ready"]:
        print(f"  ⚠️  Model not found. Run: ollama pull llama3.1:8b")
    else:
        print(f"  ✅  AI engine ready | Models: {s['models']}")
    print(f"\n  🌐  Open:  http://localhost:5000")
    print("=" * 55 + "\n")
    app.run(debug=True, port=5000)