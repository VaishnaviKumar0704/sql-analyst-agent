import os
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("GEMINI_API_KEY", "")
print("Length:", len(key))
print("Starts with AIza:", key.startswith("AIza"))
print("Has spaces or quotes:", any(c in key for c in " \"'"))
print("Model:", os.getenv("GEMINI_MODEL"))
print("First 4 characters:", key[:4])