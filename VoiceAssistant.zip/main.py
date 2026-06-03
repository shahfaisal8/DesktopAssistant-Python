import speech_recognition as sr
import pyttsx3
import pywhatkit
import datetime
import wikipedia
import pyjokes
import os
import requests
import webbrowser
import logging
import json
import threading
import re
from pathlib import Path

# ========== CONFIG ==========
OPENWEATHER_API_KEY = "7405f0504282f11b45f3740a30dd77f0"
NAME = "Friday"

APPS = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "paint": "mspaint.exe",
    "chrome": "start chrome"
}

# Data directory for simple persistence
DATA_DIR = Path("assistant_data")
DATA_DIR.mkdir(exist_ok=True)
NOTES_FILE = DATA_DIR / "notes.txt"

# ========== SETUP ==========
listener = sr.Recognizer()
engine = pyttsx3.init()
voices = engine.getProperty('voices')
engine.setProperty('voice', voices[0].id)
engine.setProperty('rate', 170)

logging.basicConfig(
    filename="assistant.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# ========== HELPERS ==========
def talk(text):
    print(f"{NAME}:", text)
    engine.say(text)
    engine.runAndWait()

def listen():
    try:
        with sr.Microphone() as source:
            print("\nListening...")
            listener.adjust_for_ambient_noise(source)
            voice = listener.listen(source)
            command = listener.recognize_google(voice).lower()
            print("You said:", command)
            return command
    except Exception as e:
        logging.warning("STT failed: %s", e)
        return ""

def get_weather(city):
    url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={OPENWEATHER_API_KEY}&units=metric"
    try:
        response = requests.get(url).json()
        if response.get("main"):
            temp = response["main"]["temp"]
            desc = response["weather"][0]["description"]
            talk(f"In {city}, it is {temp}°C with {desc}")
        else:
            talk("I couldn’t find the weather for that location")
    except Exception as e:
        logging.error("Weather error: %s", e)
        talk("Sorry, I couldn’t fetch the weather right now")

# ========== COMMAND FUNCTIONS ==========
def tell_time(_):
    now = datetime.datetime.now().strftime("%I:%M %p")
    talk(f"The current time is {now}")

def tell_date(_):
    today = datetime.datetime.now().strftime("%B %d, %Y")
    talk(f"Today is {today}")

def wiki_search(command):
    topic = command.replace("wikipedia", "").strip()
    if not topic:
        talk("What should I search on Wikipedia?")
        return
    talk(f"Searching Wikipedia for {topic}")
    try:
        info = wikipedia.summary(topic, sentences=2)
        talk(info)
    except:
        talk("Sorry, I couldn’t find anything on Wikipedia")

def weather_flow(_):
    talk("Which city?")
    city = listen()
    if city:
        get_weather(city)
    else:
        talk("I didn’t catch the city name")

def open_app(command):
    app = command.replace("open", "").strip()
    if app in APPS:
        talk(f"Opening {app}")
        os.system(APPS[app])
    else:
        talk(f"I don’t know how to open {app} yet")

def play_song(command):
    song = command.replace("play", "").strip()
    if song:
        talk(f"Playing {song} on YouTube")
        pywhatkit.playonyt(song)
    else:
        talk("What should I play?")

def search_info(command):
    term = command.replace("search", "").strip()
    if not term:
        talk("What should I search?")
        return
    try:
        talk(f"Searching for {term}")
        info = wikipedia.summary(term, sentences=2)
        talk(info)
    except:
        talk(f"Searching Google for {term}")
        pywhatkit.search(term)

def open_youtube(_): webbrowser.open("https://youtube.com")
def open_google(_): webbrowser.open("https://google.com")
def tell_joke(_): talk(pyjokes.get_joke())

def add_note(command):
    """
    Usage examples:
    - 'take a note buy eggs'
    - 'note finish DSA assignment'
    - 'remember call mom at 7'
    If no text is provided, it will ask and listen once.
    """
    text = command
    for kw in ("take a note", "remember"):
        if kw in text:
            text = text.split(kw, 1)[1].strip()
            break
    if not text:
        talk("What should I note?")
        text = listen()
    if not text:
        talk("I did not get the note.")
        return
    try:
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        with open(NOTES_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{timestamp}] {text}\n")
        talk("Noted.")
    except Exception as e:
        logging.error("Add note error: %s", e)
        talk("Sorry, I couldn't save the note.")

def read_notes(_):
    try:
        if not NOTES_FILE.exists() or NOTES_FILE.stat().st_size == 0:
            talk("You have no notes.")
            return
        talk("Here are your latest notes.")
        with open(NOTES_FILE, "r", encoding="utf-8") as f:
            lines = f.readlines()[-5:]  
        for line in lines:
            talk(line.strip())
    except Exception as e:
        logging.error("Read notes error: %s", e)
        talk("Sorry, I couldn't read your notes right now.")

def clear_notes(_):
    try:
        if NOTES_FILE.exists():
            NOTES_FILE.unlink()
        talk("Your notes have been cleared.")
    except Exception as e:
        logging.error("Clear notes error: %s", e)
        talk("Sorry, I couldn't clear your notes.")
        
def set_reminder(command):
    """
    Examples:
    - 'remind me in 10 minutes to stretch'
    - 'remind me in 30 seconds'
    - 'remind me in 2 hours to check email'
    """
    m = re.search(
        r"remind me in (\d+)\s+(second|seconds|minute|minutes|hour|hours)(?:\s+to\s+(.+))?",
        command
    )
    if not m:
        talk("Please say: remind me in 10 minutes to stretch.")
        return

    amount = int(m.group(1))
    unit = m.group(2)
    message = m.group(3) or "your reminder"

    multipliers = {
        "second": 1, "seconds": 1,
        "minute": 60, "minutes": 60,
        "hour": 3600, "hours": 3600
    }
    delay = amount * multipliers[unit]

    def alarm():
        talk(f"Reminder: {message}")

    try:
        threading.Timer(delay, alarm).start()
        talk(f"Okay, I will remind you in {amount} {unit}.")
    except Exception as e:
        logging.error("Reminder error: %s", e)
        talk("Sorry, I couldn't set the reminder.")
        
def show_help(_):
    talk(
        "I can open apps and websites, tell time and date, fetch weather, give Wikipedia summaries, "
        "play YouTube songs, tell jokes, take notes, read notes, clear notes, and set reminders. "
        "Try: take a note buy milk; read notes; clear notes; remind me in ten minutes to stretch."
    )
    

def shutdown_pc(_):
    talk("Shutting down the system")
    os.system("shutdown /s /t 1")

def restart_pc(_):
    talk("Restarting the system")
    os.system("shutdown /r /t 1")

def lock_pc(_):
    talk("Locking the system")
    os.system("rundll32.exe user32.dll,LockWorkStation")


def stop_assistant(_):
    talk("Goodbye Faisal!")
    return False



# ========== COMMAND MAP ==========
COMMANDS = {
    
    # PC Controls
    "shutdown": shutdown_pc,
    "restart": restart_pc,
    "lock": lock_pc,
    
    
    # Specific phrases first
    "open youtube": open_youtube,
    "open google": open_google,

    # Notes
    "take a note": add_note,
    "remember": add_note,
    
    "read notes": read_notes,
    "list notes": read_notes,
    "clear notes": clear_notes,

    # Reminders
    "remind me": set_reminder,

    # Info & fun
    "time": tell_time,
    "date": tell_date,
    "weather": weather_flow,
    "wikipedia": wiki_search,
    "search": search_info,
    "play": play_song,
    "joke": tell_joke,
    "help": show_help,

    # Exit
    "stop": stop_assistant,
    "exit": stop_assistant
}


# ========== MAIN LOOP ==========
def run():
    talk(f"Hello Faisal, {NAME} at your service")
    running = True
    while running:
        command = listen()
        if not command:
            continue

        matched = False
        for keyword, action in COMMANDS.items():
            if keyword in command:
                result = action(command)
                if result is False:
                    running = False
                matched = True
                break
        if not matched:
            talk("Sorry, I didn’t understand")

if __name__ == "__main__":
    run()
