import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GOOGLE_API_KEY")

if not api_key:
    print("No API Key found")
    exit(1)

genai.configure(api_key=api_key)

print("List of available models:")
try:
    for m in genai.list_models():
        if 'embedContent' in m.supported_generation_methods:
            print(f"Embedding: {m.name}")
        if 'generateContent' in m.supported_generation_methods:
            print(f"Generation: {m.name}")
except Exception as e:
    print(f"Error: {e}")
