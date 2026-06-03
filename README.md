# Desktop Voice Assistant

A Python-based desktop voice assistant designed to automate daily tasks, provide real-time information, and interact with users via voice commands. 

---

## 🚀 Features

* **Voice Recognition & Synthesis:** Speaks to you and listens to your commands in real-time.
* **Weather Updates:** Fetches live weather updates using the OpenWeather API.
* **System Automation:** Open browser tabs, search Google/YouTube, or launch local desktop applications.
* **Modular Design:** Easy to expand and add custom voice commands.

---

## 🛠️ Tech Stack

* **Language:** Python 3.x
* **Core Libraries:** 
  * `speech_recognition` (For listening to your voice)
  * `pyttsx3` (For text-to-speech feedback)
  * `requests` (For API calls)

---

## 📋 Prerequisites

Before running the application, make sure you have Python installed and an **OpenWeather API Key**. You can get a free key by signing up at [OpenWeatherMap](https://openweathermap.org/).

### System Dependencies
Depending on your OS, you might need to install `pyaudio` for microphone support.
* **Windows:** Usually installs automatically via pip.
* **Linux (Ubuntu/Debian):** 
```bash
  sudo apt-get install python3-pyaudio
