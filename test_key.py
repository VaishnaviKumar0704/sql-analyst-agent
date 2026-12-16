import os
from dotenv import load_dotenv
from google import genai

load_dotenv()
key = os.getenv("GEMINI_API_KEY")
model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

def try_door(label, **client_args):
    try:
        client = genai.Client(api_key=key, **client_args)
        reply = client.models.generate_content(
            model=model, contents="Say hi in three words"
        )
        print(label, "-> WORKS:", reply.text)
    except Exception as e:
        print(label, "-> failed:", str(e)[:150])

try_door("Gemini Developer API")
try_door("Vertex AI express mode", vertexai=True)