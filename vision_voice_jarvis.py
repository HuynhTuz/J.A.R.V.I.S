from pathlib import Path
import cv2
import threading
import queue
import wave
import winsound
import speech_recognition as sr
from piper import PiperVoice
from gesture_controller import HandHUDController, HAND_CONNECTIONS

# 1. Khởi tạo giọng nói Piper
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

# 2. Luồng nhận diện lệnh giọng nói ngầm
cmd_queue = queue.Queue()

def voice_listener():
    r = sr.Recognizer()
    try:
        mic = sr.Microphone()
        with mic as source:
            r.adjust_for_ambient_noise(source, duration=1)
        while True:
            try:
                with mic as source:
                    audio = r.listen(source, phrase_time_limit=4)
                cmd = r.recognize_google(audio).lower()
                print(f"[Heard]: {cmd}")
                cmd_queue.put(cmd)
            except:
                pass
    except Exception as e:
        print(f"[Microphone Warning] Không thể kết nối mic: {e}")

threading.Thread(target=voice_listener, daemon=True).start()

# 3. Vòng lặp giao diện HUD & Camera
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

controller = HandHUDController()

CYAN = (255, 240, 0)
WHITE = (255, 255, 255)
ALERT = (0, 140, 255)

hologram_scale = 50
current_panel = "PRIMARY HUD"

speak("Optical sensors calibrated. Ready for kinetic input, sir.")

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        continue

    frame = cv2.flip(frame, 1)
    h, w, _ = frame.shape
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    
    gesture = controller.process(rgb_frame)

    # Xử lý lệnh giọng nói
    if not cmd_queue.empty():
        voice_input = cmd_queue.get()
        if "jarvis" in voice_input or "status" in voice_input:
            speak("All kinetic tracking systems operating at maximum efficiency.")
        elif "shield" in voice_input or "defense" in voice_input:
            speak("Defensive perimeter established, sir.")
        elif "exit" in voice_input or "shutdown" in voice_input:
            speak("Disengaging interface. Goodbye, sir.")
            break

    # Xử lý cử chỉ tay
    if gesture["swipe"] == "RIGHT":
        current_panel = "TELEMETRY [MODE B]"
    elif gesture["swipe"] == "LEFT":
        current_panel = "DIAGNOSTICS [MODE A]"

    if gesture["is_pinching"]:
        hologram_scale = min(hologram_scale + 3, 110)
    else:
        hologram_scale = max(hologram_scale - 2, 45)

    # Vẽ khung xương và hiệu ứng Stark HUD
    if gesture["hand_detected"] and gesture["landmarks"]:
        lm = gesture["landmarks"]
        
        # Vẽ các đường nối xương khớp
        for start_idx, end_idx in HAND_CONNECTIONS:
            pt1 = (int(lm[start_idx].x * w), int(lm[start_idx].y * h))
            pt2 = (int(lm[end_idx].x * w), int(lm[end_idx].y * h))
            cv2.line(frame, pt1, pt2, CYAN, 2)

        # Vẽ điểm khớp
        for p in lm:
            px, py = int(p.x * w), int(p.y * h)
            cv2.circle(frame, (px, py), 4, WHITE, -1)

        # Vòng tiêu điểm tương tác
        cx, cy = gesture["center"]
        cv2.circle(frame, (cx, cy), hologram_scale, CYAN, 2)
        cv2.circle(frame, (cx, cy), 8, WHITE, -1)
        cv2.ellipse(frame, (cx, cy), (hologram_scale + 15, hologram_scale + 15), 0, 0, 90, ALERT, 3)
        cv2.ellipse(frame, (cx, cy), (hologram_scale + 15, hologram_scale + 15), 0, 180, 270, ALERT, 3)

        if gesture["is_pinching"]:
            px, py = gesture["pinch_pos"]
            cv2.putText(frame, "EXPANDING HOLOGRAM", (px + 15, py - 10), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, WHITE, 2)

    # Hiển thị thanh trạng thái
    cv2.putText(frame, f"STARK INDUSTRIES // {current_panel}", (30, 45), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, CYAN, 2)
    cv2.putText(frame, "KINETIC TRACKER: ONLINE", (30, 75), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, WHITE, 1)

    cv2.imshow("J.A.R.V.I.S. Kinetic Interface", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()