"""
assistant.py - Full-fledged Desktop Voice Assistant "Friday"
Single-file assistant that:
 - Uses speech_recognition and pyttsx3 for voice I/O
 - Controls desktop UI (open apps, run terminal commands, type, click) using pyautogui
 - Sends WhatsApp messages (pywhatkit or browser automation fallback)
 - Integrates with OpenAI ChatGPT for general Q&A (optional, via OPENAI_API_KEY)
 - Fetches weather (OpenWeatherMap) and simple news (placeholder)
 - Uses contacts.json for contact->phone mapping
 - Keeps everything in one evolving file for incremental updates
"""

import os
import time
import json
import random
import requests
import datetime
import webbrowser
import threading
import traceback
import subprocess
from pathlib import Path

import speech_recognition as sr
import pyttsx3
import pywhatkit
import wikipedia
import pyjokes
import openai
import pyautogui
import pyperclip

# ----------------------- CONFIG -----------------------
ASSISTANT_NAME = "friday"          # wake word (if you want)
VOICE_INDEX = 1                    # 0 or 1 depending on OS voices
SPEECH_RATE = 170
OPENAI_MODEL = "gpt-3.5-turbo"     # model to use if you have API access
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "")
USE_OPENAI_FALLBACK = True if OPENAI_API_KEY else False

# Contacts json filename (editable)
CONTACTS_FILE = "contacts.json"

# pyautogui safety: small pause between actions
pyautogui.PAUSE = 0.15
pyautogui.FAILSAFE = True  # move mouse to top-left to abort

# -------------------- INITIALIZE ----------------------
listener = sr.Recognizer()
engine = pyttsx3.init()
voices = engine.getProperty("voices")
try:
    engine.setProperty("voice", voices[VOICE_INDEX].id)
except Exception:
    pass
engine.setProperty("rate", SPEECH_RATE)

if OPENAI_API_KEY:
    openai.api_key = OPENAI_API_KEY
else:
    print("OpenAI key not set: ChatGPT fallback disabled.")

# Ensure contacts file exists
if not Path(CONTACTS_FILE).exists():
    sample_contacts = {"riya": "+911234567890"}
    with open(CONTACTS_FILE, "w") as f:
        json.dump(sample_contacts, f, indent=2)

# Load contacts
def load_contacts():
    try:
        with open(CONTACTS_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {}

contacts = load_contacts()

# small conversation memory (short)
conversation_history = [
    {"role": "system", "content": "You are Friday, an obedient desktop voice assistant for Faisal. Be concise and helpful."}
]

# ---------------------- UTILITIES ---------------------
def _speak(text):
    try:
        engine.say(text)
        engine.runAndWait()
    except Exception as e:
        print("TTS error:", e)

def talk(text, non_blocking=False):
    """Speak and print. If non_blocking True, speak in background thread."""
    if not text: 
        return
    print(f"Friday: {text}")
    if non_blocking:
        threading.Thread(target=_speak, args=(text,), daemon=True).start()
    else:
        _speak(text)

def listen(timeout=None, phrase_time_limit=None):
    """Listen from microphone and return recognized text or empty string."""
    try:
        with sr.Microphone() as source:
            listener.adjust_for_ambient_noise(source, duration=0.4)
            print("Listening...")
            audio = listener.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
            text = listener.recognize_google(audio)
            text = text.lower()
            # Remove wake word if present
            if ASSISTANT_NAME in text:
                text = text.replace(ASSISTANT_NAME, "").strip()
            return text
    except sr.WaitTimeoutError:
        return ""
    except sr.UnknownValueError:
        return ""
    except Exception as e:
        print("Listen error:", e)
        return ""

def safe_input(prompt):
    """Fallback typed input if mic fails."""
    try:
        return input(prompt)
    except Exception:
        return ""

# ---------------------- OPENAI -------------------------
def ask_openai(prompt, max_tokens=512):
    """Ask ChatGPT (OpenAI) and return reply text. Keeps small history for context."""
    if not OPENAI_API_KEY:
        return "ChatGPT not configured. Please set OPENAI_API_KEY environment variable."

    try:
        conversation_history.append({"role": "user", "content": prompt})
        # Trim history if too long
        if len(conversation_history) > 14:
            conversation_history[:] = conversation_history[:1] + conversation_history[-12:]

        resp = openai.ChatCompletion.create(
            model=OPENAI_MODEL,
            messages=conversation_history,
            max_tokens=max_tokens,
            temperature=0.6
        )
        text = resp.choices[0].message["content"].strip()
        conversation_history.append({"role": "assistant", "content": text})
        return text
    except Exception as e:
        print("OpenAI error:", e)
        traceback.print_exc()
        return "I couldn't reach the AI engine right now."

# ---------------------- FEATURES -----------------------
def tell_time():
    return datetime.datetime.now().strftime("%I:%M %p")

def tell_date():
    return datetime.datetime.now().strftime("%A, %B %d, %Y")

def play_on_youtube(query):
    talk(f"Playing {query} on YouTube.")
    try:
        pywhatkit.playonyt(query)
    except Exception as e:
        print("YouTube play error:", e)
        talk("Couldn't play right now.")

def search_wikipedia(topic):
    talk(f"Searching Wikipedia for {topic}")
    try:
        summary = wikipedia.summary(topic, sentences=3)
        return summary
    except Exception as e:
        print("Wikipedia error:", e)
        return None

def google_search(query):
    talk(f"Searching the web for {query}")
    try:
        pywhatkit.search(query)
    except Exception as e:
        print("Google search error:", e)
        # fallback open browser
        webbrowser.open(f"https://www.google.com/search?q={query.replace(' ', '+')}")

def open_app(path_or_name, wait=1.0):
    """Open app by name/path or a URL."""
    talk(f"Opening {path_or_name}")
    try:
        # URL
        if path_or_name.startswith("http"):
            webbrowser.open(path_or_name)
            return True
        # Registered file/exe
        try:
            os.startfile(path_or_name)
        except Exception:
            subprocess.Popen(path_or_name, shell=True)
        time.sleep(wait)
        return True
    except Exception as e:
        print("open_app error:", e)
        talk("Couldn't open that application.")
        return False

def open_terminal_and_run(cmd=""):
    """
    Opens Windows cmd and types the command. Works for Windows.
    For other platforms, call appropriate terminal command.
    """
    talk("Opening terminal.")
    try:
        # Windows approach
        subprocess.Popen("start cmd", shell=True)
    except Exception:
        try:
            subprocess.Popen(["cmd.exe"])
        except Exception as e:
            print("Terminal open error:", e)
            talk("Couldn't open terminal.")
            return
    time.sleep(1.0)
    if cmd:
        pyperclip.copy(cmd)
        # paste then enter
        pyautogui.hotkey('ctrl', 'v')
        time.sleep(0.1)
        pyautogui.press('enter')
    return

def send_whatsapp_instant(contact_name, message):
    """Use contacts.json mapping and pywhatkit to send whatsapp via web (requires logged in)."""
    contact_key = contact_name.lower()
    contacts_local = load_contacts()
    phone = contacts_local.get(contact_key)
    if not phone:
        talk(f"I don't have {contact_name} in contacts.")
        return False
    talk(f"Sending WhatsApp message to {contact_name}.")
    try:
        # sendwhatmsg_instantly opens WhatsApp Web and sends message
        pywhatkit.sendwhatmsg_instantly(phone, message, wait_time=10, tab_close=True, close_time=3)
        time.sleep(2)
        talk("Message sent.")
        return True
    except Exception as e:
        print("WhatsApp send error:", e)
        talk("Automatic send failed; I'll open the chat for you.")
        webbrowser.open(f"https://web.whatsapp.com/send?phone={phone}&text={pywhatkit.quote(message)}")
        return False

def open_whatsapp_and_type(contact_name, message):
    """Fallback: open WhatsApp Web and attempt to paste+send via pyautogui after waiting."""
    contacts_local = load_contacts()
    phone = contacts_local.get(contact_name.lower())
    if not phone:
        talk(f"I don't have {contact_name} in contacts.")
        return False
    webbrowser.open(f"https://web.whatsapp.com/send?phone={phone}")
    talk("Opening WhatsApp Web - please ensure you're logged in.")
    time.sleep(6)
    pyperclip.copy(message)
    pyautogui.hotkey('ctrl', 'v')
    time.sleep(0.2)
    pyautogui.press('enter')
    talk("Message attempted.")
    return True

def get_weather(city):
    if not OPENWEATHER_API_KEY:
        talk("Weather API key not configured.")
        return
    talk(f"Fetching weather for {city}")
    try:
        url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={OPENWEATHER_API_KEY}&units=metric"
        r = requests.get(url, timeout=6)
        data = r.json()
        if r.status_code == 200 and "main" in data:
            temp = data["main"]["temp"]
            desc = data["weather"][0]["description"]
            talk(f"In {city} it is {temp}°C with {desc}")
        else:
            talk("I couldn't find that city.")
    except Exception as e:
        print("Weather error:", e)
        talk("Weather fetch failed.")

def take_note(text):
    """Save a quick note to notes.txt"""
    filename = "notes.txt"
    with open(filename, "a", encoding="utf-8") as f:
        f.write(f"{datetime.datetime.now().isoformat()} - {text}\n")
    talk("Note saved.")

def read_notes():
    filename = "notes.txt"
    if not Path(filename).exists():
        talk("No notes found.")
        return
    with open(filename, "r", encoding="utf-8") as f:
        content = f.read().strip()
    if content:
        talk("Here are your notes.")
        talk(content)
    else:
        talk("Your notes are empty.")

# ------------------ COMMAND PROCESSOR -------------------
def process_command(command):
    command = command.lower().strip()
    if not command:
        return

    print("You:", command)

    # EXIT / STOP
    if any(k in command for k in ["exit", "stop", "quit", "shutdown friday"]):
        talk("Are you sure you want to exit? Say yes to confirm.", non_blocking=False)
        confirm = listen(timeout=5, phrase_time_limit=4)
        if "yes" in confirm:
            talk("Shutting down. Goodbye Faisal.")
            raise SystemExit
        else:
            talk("Cancelled.")

    # GREETINGS
    if any(g in command for g in ["hello", "hi", "hey"]):
        talk(random.choice([f"Hello Faisal, how can I help?", "At your service, Faisal."]))
        return

    # TIME / DATE
    if "time" in command:
        talk(f"The time is {tell_time()}")
        return
    if "date" in command or "today" in command:
        talk(f"Today is {tell_date()}")
        return

    # PLAY
    if command.startswith("play ") or "play " in command:
        song = command.replace("play", "").strip()
        if song:
            play_on_youtube(song)
        else:
            talk("What should I play?")
        return

    # WIKIPEDIA / SEARCH
    if "wikipedia" in command or command.startswith("search "):
        topic = command.replace("wikipedia", "").replace("search", "").strip()
        if not topic:
            talk("What should I search for?")
            topic = listen()
        if topic:
            talk(f"Searching Wikipedia for {topic}")
            summary = search_wikipedia(topic)
            if summary:
                talk(summary)
            else:
                talk("No summary found on Wikipedia. I'll search the web.")
                google_search(topic)
        return

    # WEATHER
    if "weather" in command:
        city = command.replace("weather", "").strip()
        if not city:
            talk("Which city?")
            city = listen()
        if city:
            get_weather(city)
        return

    # OPEN / LAUNCH
    if command.startswith("open ") or command.startswith("launch "):
        target = command.replace("open", "").replace("launch", "").strip()
        if target:
            # Support "open terminal and run ipconfig" pattern
            if "terminal" in target or "cmd" in target:
                # If user specified "run <cmd>"
                if "run" in command:
                    parts = command.split("run", 1)
                    to_run = parts[1].strip()
                    open_terminal_and_run(to_run)
                else:
                    open_app("cmd")
                return
            # General open
            open_app(target)
        else:
            talk("What should I open?")
        return

    # RUN / EXECUTE direct commands -> open terminal and run
    if command.startswith("run ") or command.startswith("execute "):
        cmd_to_run = command.replace("run", "").replace("execute", "").strip()
        if cmd_to_run:
            open_terminal_and_run(cmd_to_run)
        else:
            talk("Which command?")
        return

    # WHATSAPP / TEXT
    if command.startswith("text ") or command.startswith("message ") or command.startswith("send "):
        # Expects "text <contact> <message>"
        tokens = command.split()
        if len(tokens) >= 3:
            contact = tokens[1]
            message = " ".join(tokens[2:])
            # try instant send
            success = send_whatsapp_instant(contact, message)
            if not success:
                # fallback automation
                open_whatsapp_and_type(contact, message)
        else:
            talk("Who do you want to text and what is the message?")
            # follow-up
            talk("Please say contact name.")
            contact = listen()
            if not contact:
                talk("Contact not given.")
                return
            talk("Please say the message.")
            message = listen()
            if message:
                success = send_whatsapp_instant(contact, message)
                if not success:
                    open_whatsapp_and_type(contact, message)
        return

    # NOTES
    if command.startswith("note ") or command.startswith("take note"):
        # e.g., "note buy groceries tomorrow"
        note_text = command.replace("note", "").replace("take note", "").strip()
        if not note_text:
            talk("What should I note?")
            note_text = listen()
        if note_text:
            take_note(note_text)
        return

    if "read notes" in command or "show notes" in command:
        read_notes()
        return

    # JOKES
    if "joke" in command:
        talk(pyjokes.get_joke())
        return

    # If none matched -> use ChatGPT (if allowed) else search web
    talk("Let me think about that.")
    if USE_OPENAI_FALLBACK:
        answer = ask_openai(command)
        talk(answer)
    else:
        # fallback: quick web search
        google_search(command)

# ----------------------- MAIN LOOP ---------------------
def main_loop():
    talk("Hello Faisal, Friday online and ready.", non_blocking=False)
    time.sleep(0.3)
    while True:
        try:
            text = listen(timeout=6, phrase_time_limit=8)
            if not text:
                # loop continues silently; you can allow typed input fallback if desired
                continue
            process_command(text)
        except SystemExit:
            break
        except KeyboardInterrupt:
            print("Interrupted by user.")
            break
        except Exception as e:
            print("Main loop error:", e)
            traceback.print_exc()
            talk("Sorry, I encountered an error. Restarting listening.")
            time.sleep(1)

if __name__ == "__main__":
    main_loop()
