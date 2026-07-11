import os
import json

from dotenv import load_dotenv

import webbrowser
import speech_recognition as sr
import pyttsx3
from fastapi import FastAPI
from deep_translator import GoogleTranslator
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from groq import Groq


import threading
import pystray
from PIL import Image, ImageDraw

MAX_HISTORY = 20
chat_history = []

WAKE_WORD = "dost"


load_dotenv()

client = Groq(
        api_key=os.environ.get("GROQ_API_KEY"),
    )

class ChatRequest(BaseModel):
    message : str


app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True
)




def get_bot_response(user_message: str):
    

    global chat_history

    messages = [
        {
            "role": "system",
            "content": (
                "You are a helpful AI assistant. "
                "Give short, clear, and complete answers in 1-2 sentences. "
                "Do not cut sentences and be on point. "
                "If user says exit reply Nice talking to you Suyash, Goodbye"
            )
        }
    ]

    # Add previous conversation
    messages.extend(chat_history)

    # Add current user message
    messages.append({
        "role": "user",
        "content": user_message
    })

    chat_completion = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=messages,
        max_tokens=150,
        temperature=0.3,
        stream=False
    )

    reply = chat_completion.choices[0].message.content

    # Save conversation to memory
    chat_history.append({
        "role": "user",
        "content": user_message
    })

    chat_history.append({
        "role": "assistant",
        "content": reply
    })

    # Limit memory size
    chat_history = chat_history[-MAX_HISTORY:]

    return reply




translator = GoogleTranslator(source="auto", target="en")

current_language = "en"  

r = sr.Recognizer()

def translate_text(text, target_lang):
    try:
        return GoogleTranslator(source="auto", target=target_lang).translate(text)
    except:
        return text


def handle_language_switch(text):
    global current_language

    if "speak in hindi" in text or "hindi mein bolo" in text:
        current_language = "hi"
        reply = "Aab main hindi mai bolunga"
        speak(reply)
        print("Assistant: ",reply)
        return True

    elif "speak in english" in text or "english mein bolo" in text:
        current_language = "en"
        reply = "Now I will speak in English"
        speak(reply)
        print("Assistant: ",reply)
        return True

    return False


    
    
def speak(text):
    engine = pyttsx3.init()
    voices = engine.getProperty('voices')

    
    if current_language == "hi":
        # Try to find Hindi voice
        for voice in voices:
            if "hi" in voice.id.lower() or "hindi" in voice.name.lower():
                engine.setProperty('voice', voice.id)
                break
    else:
        # Default English voice
        engine.setProperty('voice', voices[0].id)

    engine.say(text)
    engine.runAndWait()
    


APP_PATHS = {
    "chrome": {"win": "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe", "cmd": "google-chrome"},
    "vs code": {"win": "C:\\Users\\suyash\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe", "cmd": "code"},
}

def execute_system_command(text):
    for name, paths in APP_PATHS.items():
        if f"open {name}" in text:
            speak(f"Opening {name}")
            try:
                os.startfile(paths["win"])
            except AttributeError:
                os.system(paths["cmd"])
            return True
    if "open" in text:
        speak("Sorry, currently I don't have access to it")
        return True
    return False



def handle_web_search(text):
    
    if "search for" in text:
        query = text.replace("search for", "").strip()
        
    elif "search" in text:
        query = text.replace("search", "").strip()
        
    else: 
        return False
    
    if query == "":
        speak("What should I search for?")
        return True
    
    speak(f"Searching for {query}")
    
    url = f"https://www.google.com/search?q={query}"
    webbrowser.open(url)
    
    return True
   
   
  
   
NOTES_FILE = "notes.json"


def load_notes():
    if not os.path.exists(NOTES_FILE):
        return []
    try:
        with open(NOTES_FILE, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        return []


def save_notes(notes):
    with open(NOTES_FILE, "w") as f:
        json.dump(notes, f, indent=2)


def add_note(note_text):
    notes = load_notes()
    notes.append(note_text)
    save_notes(notes)


def handle_notes(text):
    if "remind me to" in text:
        note_text = text.split("remind me to", 1)[1].strip()
        if not note_text:
            speak("What should I remind you about?")
            return True
        add_note(note_text)
        speak(f"Okay, I'll remember to {note_text}")
        return True

    if "what are my reminders" in text or "read my reminders" in text or "read my notes" in text:
        notes = load_notes()
        if not notes:
            speak("You don't have any reminders saved.")
        else:
            speak("Here are your reminders: " + ", ".join(notes))
        return True

    if "clear my reminders" in text or "delete my reminders" in text:
        save_notes([])
        speak("I've cleared all your reminders.")
        return True

    return False
 

from datetime import datetime

def handle_time_query(text):
    if "time" in text and "what" in text:
        speak(f"It's {datetime.now().strftime('%I:%M %p')}")
        return True
    if "date" in text or "today" in text:
        speak(f"Today is {datetime.now().strftime('%A, %B %d')}")
        return True
    return False


def check_wake_word(text):
    if WAKE_WORD in text:
        cleaned_text = text.replace(WAKE_WORD, "").strip()
        return True, cleaned_text
    
    return False, text  




def command():
    flag=True
    count = 0
    while flag:
        try:
            with sr.Microphone() as source:
                r.adjust_for_ambient_noise(source)
                print("Listening to you Suyash, ask now...")
                audioin = r.listen(source)
                my_text = r.recognize_google(audioin)
                my_text = my_text.lower()
                print("You: ",my_text)
                
                is_awake, my_text = check_wake_word(my_text)
                if not is_awake:
                    continue
                
                
                if handle_language_switch(my_text):
                    continue
                
                if handle_web_search(my_text):
                    continue
                
                if execute_system_command(my_text):
                    continue
                
                if handle_time_query(my_text):
                    continue
                
                if handle_notes(my_text):
                    continue
                
                if my_text == "exit": flag = False
                
                reply = get_bot_response(my_text)
                
                
                if current_language != "en":
                    reply = translate_text(reply, current_language)

                speak(reply)
                print("Assistant: ",reply)
                
        except Exception as e:
            print("Error",e)
            reply = "Could not hear you Suyash, Sorry!"
            speak(reply)
            print("Assistant: ",reply)
            if count >= 2: flag = False
            count+=1
    


  
def create_tray_icon_image():
    image = Image.new("RGB", (64, 64), "black")
    draw = ImageDraw.Draw(image)
    draw.ellipse((8, 8, 56, 56), fill="deepskyblue")
    return image


def on_quit(icon, item):
    icon.stop()
    os._exit(0)

if __name__ == "__main__":
    listener_thread = threading.Thread(target=command, daemon=True)
    listener_thread.start()

    tray_icon = pystray.Icon(
        "Dost",
        create_tray_icon_image(),
        "Dost is listening",
        menu=pystray.Menu(pystray.MenuItem("Quit", on_quit))
    )
    tray_icon.run()