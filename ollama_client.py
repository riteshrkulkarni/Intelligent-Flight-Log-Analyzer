import requests

OLLAMA_URL  = "http://localhost:11434/api"
MODEL_NAME  = "llama3.1:8b"

SYSTEM_PROMPT = """You are an expert ArduPilot drone flight log analyst with deep knowledge of:
- MAVLink protocol and ArduPilot firmware internals
- Flight dynamics: GPS accuracy, attitude control (roll/pitch/yaw), barometric altitude
- Battery health, voltage sag, and power management
- Vibration analysis, motor health, and frame rigidity
- RC input patterns and flight mode transitions (STABILIZE, LOITER, AUTO, RTL, LAND, etc.)
- ArduPilot error subsystem codes and their real-world meanings
- Safety best practices for drone operations

When analyzing flight logs always:
1. Provide a clear chronological narrative from arming to landing
2. Identify ALL anomalies, warnings, and errors with plain-English explanations
3. Assess each subsystem with a status (Good / Warning / Critical)
4. Give specific, actionable recommendations to improve safety and performance
5. Use clear section headings with emoji indicators
6. Be technically precise yet understandable to a non-expert pilot"""


def analyze_log(log_summary: str) -> str:
    prompt = f"""Perform a complete professional analysis of this ArduPilot .bin flight log data.

Structure your response with these exact sections:

## 🛸 Flight Overview
(Total duration, distance covered, max altitude, flight modes used, takeoff/landing summary)

## 📡 GPS & Navigation Analysis
(Signal quality, HDOP values, satellite count, position accuracy, speed profile)

## 🎯 Attitude & Stability Analysis
(Roll/pitch/yaw behavior, control response, any instability or oscillation detected)

## 🔋 Battery & Power Analysis
(Voltage sag, current draw patterns, estimated remaining capacity, health assessment)

## 📳 Vibration & Motor Health
(Vibration levels per axis, motor balance, frame rigidity, propeller condition assessment)

## ⚠️ Errors & Warnings
(Every error found, its subsystem, likely cause, and severity)

## ✅ Recommendations
(Specific actionable improvements: hardware tuning, software parameters, flying technique, maintenance)

## 📊 Overall Flight Score
(Rate each subsystem: GPS, Battery, Stability, Vibration, Safety — with a brief verdict)

Here is the complete flight log data:

{log_summary}
"""

    payload = {
        "model":  MODEL_NAME,
        "prompt": prompt,
        "system": SYSTEM_PROMPT,
        "stream": False,
        "options": {
            "temperature": 0.3,
            "num_predict": 4000,
            "top_p": 0.9,
        }
    }

    try:
        resp = requests.post(f"{OLLAMA_URL}/generate", json=payload, timeout=300)
        resp.raise_for_status()
        return resp.json().get("response", "No response received from model.")
    except requests.exceptions.ConnectionError:
        return "AI engine is not running. Please start the local AI server and try again."
    except Exception as e:
        return f"Analysis error: {str(e)}"


def chat_with_log(log_summary: str, chat_history: list, user_message: str) -> str:
    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT + f"\n\nThe following flight log has already been analyzed. Use it as context for all follow-up questions:\n\n{log_summary}"
        }
    ]
    for turn in chat_history:
        messages.append({"role": turn["role"], "content": turn["content"]})
    messages.append({"role": "user", "content": user_message})

    payload = {
        "model":    MODEL_NAME,
        "messages": messages,
        "stream":   False,
        "options": {
            "temperature": 0.4,
            "num_predict": 1200,
        }
    }

    try:
        resp = requests.post(f"{OLLAMA_URL}/chat", json=payload, timeout=120)
        resp.raise_for_status()
        return resp.json().get("message", {}).get("content", "No response received.")
    except requests.exceptions.ConnectionError:
        return "AI engine is not running. Please start the local AI server."
    except Exception as e:
        return f"Error: {str(e)}"


def check_status() -> dict:
    try:
        resp   = requests.get(f"{OLLAMA_URL}/tags", timeout=5)
        models = [m["name"] for m in resp.json().get("models", [])]
        return {
            "running":     True,
            "models":      models,
            "model_ready": any(MODEL_NAME.split(":")[0] in m for m in models)
        }
    except:
        return {"running": False, "models": [], "model_ready": False}