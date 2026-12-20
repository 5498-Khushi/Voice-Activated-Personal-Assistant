# Voice-Activated Personal Assistant

## Overview
A Python-based voice assistant that listens to voice commands, processes them, and responds using speech synthesis.

## Features
- Speech recognition and text-to-speech
- Open websites using voice commands
- Current date and time
- Weather information by city
- Set reminders
- Category-wise and country-wise news
- Wikipedia search using natural-language questions

## Technologies Used
- Python
- SpeechRecognition
- PyAudio
- pyttsx3
- Requests
- spaCy
- Wikipedia
- Python-dotenv
- REST APIs

## Installation

1. Clone this repository.
2. Create and activate a virtual environment.
3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Download the spaCy English model:

```bash
python -m spacy download en_core_web_sm
```

5. Create a `.env` file and add your API keys:

```env
OPENWEATHER_API_KEY=your_openweather_api_key
NEWS_API_KEY=your_newsapi_key
```

6. Run the application:

```bash
python main.py
```

## Note
API keys are not included in this repository. Users must provide their own API keys.