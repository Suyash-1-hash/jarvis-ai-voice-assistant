import os

from dotenv import load_dotenv

import webbrowser
import speech_recognition as sr
import pyttsx3
from fastapi import FastAPI
from deep_translator import GoogleTranslator
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from groq import Groq

MAX_HISTORY = 20
chat_history = []

WAKE_WORD = "jarvis"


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
    



def execute_system_command(text):

    if "open chrome" in text:
        speak("Opening Google Chrome")
        os.startfile("C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe")
        return True
    
    elif "open vs code" in text or "open vscode" in text:
        speak("Opening Visual Studio Code")
        os.startfile("C:\\Users\\suyash\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe")
        return True
    
    elif "open" in text:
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
    


  
  
if __name__ == "__main__":
    command()