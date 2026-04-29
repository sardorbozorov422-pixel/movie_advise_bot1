import logging
import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=GEMINI_API_KEY)

try:
    model = genai.GenerativeModel('gemini-flash-lite-latest')
    response = model.generate_content("Salom")
    print("Success:", response.text)
except Exception as e:
    import traceback
    traceback.print_exc()
