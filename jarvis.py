from pathlib import Path
import wave
import winsound
from piper import PiperVoice

BASE_DIR = Path(__file__).resolve().parent
model_path = BASE_DIR / "models" / "en_GB-alan-medium.onnx"
config_path = BASE_DIR / "models" / "en_GB-alan-medium.onnx.json"
output_wav = BASE_DIR / "output.wav"

if not model_path.exists() or not config_path.exists():
    raise FileNotFoundError(f"Missing model files in: {BASE_DIR / 'models'}")


voice = PiperVoice.load(str(model_path), config_path=str(config_path))

def speak(text: str):
    print(f"JARVIS: {text}")
    
   
    with wave.open(str(output_wav), "wb") as wav_file:
        voice.synthesize_wav(text, wav_file)
        
    
    winsound.PlaySound(str(output_wav), winsound.SND_FILENAME)
    

speak("At your service, sir. All systems are operational.")