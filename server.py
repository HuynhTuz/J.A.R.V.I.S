import asyncio
import json
import websockets
from jarvis import speak

async def handler(websocket):
    print("HUD Interface connected!")
    async for message in websocket:
        data = json.loads(message)
        if data.get("action") == "speak":
            text = data.get("text", "Protocol initiated, sir.")
            await websocket.send(json.dumps({"status": "speaking"}))
            speak(text)
            await websocket.send(json.dumps({"status": "idle"}))

async def main():
    async with websockets.serve(handler, "localhost", 8765):
        print("HUD WebSocket server running on ws://localhost:8765")
        await asyncio.Future()

if __name__ == "__main__":
    asyncio.run(main())