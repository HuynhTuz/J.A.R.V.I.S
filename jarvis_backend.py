import re
import asyncio
import json
import os
import queue
import threading
import wave
import winsound
from pathlib import Path
from google import genai
import psutil
import speech_recognition as sr
from piper import PiperVoice
from websockets.asyncio.server import serve
import datetime
import webbrowser
from dotenv import load_dotenv


load_dotenv()
# 1. Khởi tạo mô hình Gemini/Gemma AI
client = genai.Client()

SYS_INSTRUCTION = (
    "You are J.A.R.V.I.S., the AI assistant created by Tony Stark. "
    "Respond in British English with a polite, intelligent, and slightly witty tone. "
    "Keep answers concise (1-2 sentences). "
    "CRITICAL RULE 1: If the user asks to display a 3D shape, include [SHAPE:shape_name] at the end. "
    "CRITICAL RULE 2: If the user asks to open a website, figure out the URL and include [WEB:full_url] at the end (Example: [WEB:https://www.netflix.com] or [WEB:https://open.spotify.com]). "
    "CRITICAL RULE 3: If the user asks to open a local desktop application, include [APP:app_name] at the end (Example:[APP:calc])."

    "USER CONTEXT: "
    "1. MY WORK: The user is software engineer. "
    "2. MY GOALS: The user manages a rigorous schedule and aims for maximum productivity and structural efficiency. "
    "3. HOW I LIKE IT: The user prefers direct, highly analytical answers. When discussing software requirements or time management, prioritize logical frameworks and skip generic advice. "
)

# ==========================================
# DEFINE AGENT TOOLS (FUNCTION CALLING)
# ==========================================

def get_todays_schedule() -> str:
    """Fetches the user's daily schedule and meetings."""
    # Placeholder: You can plug in the real Google Calendar API here later.
    return "At 2:00 PM you have a System Analysis Review, followed by a Mobile Commerce Project Sync at 5:00 PM."

def search_knowledge_base(query: str) -> str:
    """Searches the web or local documents for factual answers."""
    # Placeholder: You can plug in DuckDuckGo search or BeautifulSoup here later.
    return f"Simulated search data for '{query}': The requested framework requires Python 3.10 or higher."

# ==========================================

# Initialize a Chat session with tools connected
chat_session = client.chats.create(
    model="gemini-3.6-flash",
    config={
        "system_instruction": SYS_INSTRUCTION,
        "tools": [get_todays_schedule, search_knowledge_base] # <--- Tools injected here
    }
)

def ask_llm(user_prompt: str) -> str:
    """Sends the prompt to the AI via the Chat API."""
    try:
        # Get real-time system clock data
        current_time = datetime.datetime.now().strftime("%I:%M %p")
        current_date = datetime.datetime.now().strftime("%A, %B %d, %Y")
        
        # Silently inject the time into the prompt
        context_prompt = f"{user_prompt}\n[System Context: The exact local time right now is {current_time} on {current_date}]"
        
        # Use send_message to avoid the AFC warning
        response = chat_session.send_message(context_prompt)
        return response.text.strip()
    except Exception as e:
        print(f"[LLM Error]: {e}")
        return "I am currently unable to access my external knowledge mainframe, sir."

# 2. Khởi tạo mô hình giọng nói Piper
BASE_DIR = Path(__file__).resolve().parent
model_path = BASE_DIR / "models" / "en_GB-alan-medium.onnx"
config_path = BASE_DIR / "models" / "en_GB-alan-medium.onnx.json"
output_wav = BASE_DIR / "output.wav"

voice = PiperVoice.load(str(model_path), config_path=str(config_path))

def speak(text: str):
    print(f"JARVIS: {text}")
    with wave.open(str(output_wav), "wb") as wav_file:
        voice.synthesize_wav(text, wav_file)
    winsound.PlaySound(str(output_wav), winsound.SND_FILENAME)

connected_clients = set()
voice_event_queue = queue.Queue()

def process_command(user_command: str):
    """Processes any request through LLM, shapes, web URLs, and apps."""
    print(f"[Processing Request]: {user_command}")
    reply = ask_llm(user_command)

    # 1. 3D Shape Morphing
    shape_match = re.search(r'\[SHAPE:(.*?)\]', reply, re.IGNORECASE)
    if shape_match:
        shape_name = shape_match.group(1).lower().strip()
        voice_event_queue.put({"event": "morph", "target": shape_name})
        reply = re.sub(r'\[SHAPE:.*?\]', '', reply, flags=re.IGNORECASE).strip()

    # 2. Dynamic Web Opening
    web_match = re.search(r'\[WEB:(.*?)\]', reply, re.IGNORECASE)
    if web_match:
        url = web_match.group(1).strip()
        webbrowser.open(url)
        reply = re.sub(r'\[WEB:.*?\]', '', reply, flags=re.IGNORECASE).strip()

    # 3. Dynamic Desktop Apps
    app_match = re.search(r'\[APP:(.*?)\]', reply, re.IGNORECASE)
    if app_match:
        app_name = app_match.group(1).lower().strip()
        try:
            os.system(f"start {app_name}")
        except Exception as e:
            print(f"Failed to open app: {e}")
        reply = re.sub(r'\[APP:.*?\]', '', reply, flags=re.IGNORECASE).strip()

    # Display caption and speak reply
    voice_event_queue.put({"event": "caption", "text": reply})
    speak(reply)

# 3. Luồng lắng nghe âm thanh liên tục
def listen_loop():
    r = sr.Recognizer()
    mic = sr.Microphone()
    with mic as source:
        r.adjust_for_ambient_noise(source, duration=1)
    print("[Voice] Acoustic sensors active. Say 'Hey Jarvis' to wake or 'Jarvis [request]' to command.")

    while True:
        try:
            with mic as source:
                # 5-second window captures either "Hey Jarvis" or "Jarvis open Spotify"
                audio = r.listen(source, phrase_time_limit=5)
            cmd = r.recognize_google(audio).lower()
            print(f"[Acoustic Input]: {cmd}")

            # MODE 1: "HEY JARVIS" -> Boot Interface & Standby
            if "hey jarvis" in cmd:
                hud_path = f"file:///{str(BASE_DIR / 'jarvis_hud.html').replace(chr(92), '/')}"
                webbrowser.open(hud_path)
                voice_event_queue.put({"event": "wake", "text": cmd})
                speak("Online and awaiting instructions, sir.")

            # MODE 2: "JARVIS" -> Listen & Execute Requests
            elif "jarvis" in cmd:
                # Strip out the word "jarvis" to see if a command was spoken in the same breath
                command_body = re.sub(r'\bjarvis\b', '', cmd).strip()

                if command_body:
                    # Executed directly (e.g. "Jarvis open YouTube")
                    voice_event_queue.put({"event": "wake", "text": cmd})
                    process_command(command_body)
                else:
                    # Spoke only "Jarvis" -> prompt and actively capture the next sentence
                    voice_event_queue.put({"event": "wake", "text": cmd})
                    speak("Yes, sir?")
                    print("[Voice] Listening for your request...")
                    with mic as source:
                        follow_up_audio = r.listen(source, phrase_time_limit=8)
                    follow_up = r.recognize_google(follow_up_audio).lower()
                    process_command(follow_up)

        except sr.UnknownValueError:
            pass
        except Exception as e:
            print(f"[Voice Error]: {e}")

threading.Thread(target=listen_loop, daemon=True).start()

# 4. WebSocket Server truyền dữ liệu xuống giao diện Three.js
async def handler(websocket):
    connected_clients.add(websocket)
    try:
        while True:
            # Gửi các sự kiện giọng nói và phụ đề
            while not voice_event_queue.empty():
                evt = voice_event_queue.get()
                await websocket.send(json.dumps(evt))

            # Truyền tải thông số phần cứng
            cpu = psutil.cpu_percent()
            mem = psutil.virtual_memory().percent
            await websocket.send(json.dumps({
                "event": "telemetry",
                "cpu": cpu,
                "memory": mem
            }))
            await asyncio.sleep(0.5)
    except Exception:
        pass
    finally:
        connected_clients.remove(websocket)

async def main():
    async with serve(handler, "localhost", 8765):
        print("Backend online trên ws://localhost:8765")
        await asyncio.Future()

if __name__ == "__main__":
    speak("Systems online. How may I assist you today, sir?")
    asyncio.run(main())