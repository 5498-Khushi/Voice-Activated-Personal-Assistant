import speech_recognition as sr
import pyttsx3
import webbrowser
from datetime import datetime
import os
from dotenv import load_dotenv
import requests
import spacy
import time
import re
import threading
import queue
import wikipedia

reminder_queue=queue.Queue()

nlp=spacy.load("en_core_web_sm")

load_dotenv()
API_KEY=os.getenv("OPENWEATHER_API_KEY")
NEWS_API_KEY=os.getenv("NEWS_API_KEY")

recognizer=sr.Recognizer()
engine=pyttsx3.init("sapi5")

engine.setProperty('rate',100)
engine.setProperty('voice',1.0)
voices=engine.getProperty('voices')
engine.setProperty('voices',voices[0].id)

def speak(text):
    engine=pyttsx3.init()
    engine.stop()
    engine.say(text)
    print("Assistant: ",text)
    engine.runAndWait()
def listen():
    with sr.Microphone() as source:
        print("Listening...")
        recognizer.adjust_for_ambient_noise(source)
        audio=recognizer.listen(source)
        print("Audio Captured")

    try:
        text=recognizer.recognize_google(audio,language="en-IN")
        print("You said: ",text)
        return text
    except sr.UnknownValueError:
        speak("sorry, i could not understand")
        return None
    except sr.RequestError:
        speak("Could not connect to the recognition server")
        return None

def process_command(command):
    command=command.lower().strip()
    if "stop" in command or "goodbye" in command or "exit" in command:
        speak("Goodbye! Have a nice day.")
        return False
    elif "youtube" in command:
        speak("opening youtube")
        webbrowser.open("https://www.youtube.com")
    elif "google" in command:
        speak("opening google")
        webbrowser.open("https://www.google.com")
    elif "linkedIn" in command:
        speak("Opening LinkedIn")
        webbrowser.open("https://www.linkedin.com")
    elif "time" in command:
        current_time=datetime.now().strftime("%I:%M:%p")
        speak(f"The current time is {current_time}")
    elif "date" in command:
        current_date=datetime.now().strftime("%d:%B:%Y")
        speak(f"Today's date is {current_date}")
    elif "weather" in command or "temperature" in command or "forecast" in command:
        city=extract_location(command)
        print("City returned:", repr(city))
        if city:
            try:
                weather_report=get_weather(city)
                speak(weather_report)
            except requests.exceptions.RequestException:
                speak("Sorry, I could not fetch the weather")
            except (KeyError,IndexError,TypeError):
                speak("Sorry, I received unexcepted weather data")
        else:
            speak("Sorry, I could not understant the location.")
    elif "remind" in command:
        message,seconds=extract_reminder(command)
        print("message",message)
        print("time:",seconds)
        if message and seconds:
            set_reminder(message,seconds)
        else:
            speak("Sorry i could not catch that")
    elif "news" in command:
        topics={
            "technology":"technology",
            "tech":"technology",
            "sports":"sports",
            "business":"business",
            "entertainment":"entertainment",
            "science":"science",
            "health":"health"
        }
        countries = {
            "india": "India",
            "usa": "United States",
            "america": "United States",
            "united states": "United States",
            "uk": "United Kingdom",
            "britain": "United Kingdom",
            "united kingdom": "United Kingdom",
            "canada": "Canada",
            "australia": "Australia",
            "germany": "Germany",
            "france": "France"
        }            
        selected_country=None
        selected_category=None
        for keyword,country in countries.items():
            if re.search(r"\b"+re.escape(keyword)+r"\b",command):
                selected_country=country
                break
        for keyword,category in topics.items():
            if keyword in command:
                selected_category=category
                break
        try:   
            if selected_country:
                if selected_category:
                    speak(f"Here is the latest {selected_category} news from {selected_country}.")
                else:
                    speak(f"Here is the latest news about {selected_country}.")
                get_country_news(selected_country,selected_category)  
            else:
                topic = selected_category or "general"
                speak(f"Here are the latest {topic} news headlines.")
                get_news(topic)            
        except requests.exceptions.RequestException:
            speak("Sorry,I could not fetch the news")
    elif any(word in command for word in [
        "who is","what is","tell me about","let me know about","who was","who is",
        "where is","where was","when was","when is"
    ]):
        query=command
        query=re.sub(r"^(who is|what is|tell me about|let me know about|who was|who is|where is|where was|when was|when is)\s+","",query)
        query=query.strip("?.!,")
        speak(f"Searching wikipedia for {query}")
        get_wikipedia_info(query)   
        return True
    else:
        speak("Sorry, I don't understand that command.")
    return True

def get_weather(city):
    geo_url = "https://api.openweathermap.org/geo/1.0/direct"
    geo_params={
        "q":city,
        "limit": 1,
        "appid": API_KEY
    }
    geo_response=requests.get(geo_url,params=geo_params,timeout=10)
    geo_response.raise_for_status()
    locations=geo_response.json()
    if not locations:
        return "City not found"
    latitude=locations[0]["lat"]
    longitude=locations[0]["lon"]

    weather_url="https://api.openweathermap.org/data/2.5/weather"
    weather_params={
        "lat":latitude,
        "lon":longitude,
        "appid":API_KEY,
        "units":"metric"
    }
    weather_response=requests.get(weather_url,params=weather_params,timeout=10)
    weather_response.raise_for_status()
    weather_data=weather_response.json()
    temperature=weather_data["main"]["temp"]
    description=weather_data["weather"][0]["description"]
    humidity=weather_data["main"]["humidity"]

    return f"The temperature in {city} is {temperature} degree celcius, with {description}. Humidity is {humidity} percentage."

def extract_location(command):
    doc=nlp(command)
    for entity in doc.ents:
        if entity.label_ in ["GPE","LOC"]:
            print("Found by spaCy:", entity.text)
            return entity.text
    command=command.lower().strip()
    patterns=[
        r"(?:weather|forecast|temperature)\s+(?:in|of|for)\s+(.+)",
        r"(.+?)\s+(?:weather|forecast)",
        r"(?:what is |tell me )?(?:the)?(?:weather|forecast|temperature)\s+(?:in|of|for)\s+(.+)"
    ]
    for pattern in patterns:
        match=re.search(pattern,command)
        if match:
            location=match.group(1).strip()
            location=re.sub(
                r"\b(today|tomorrow|please|right now|currently)\b.*$","",location
            ).strip()
            location=location.strip("?!.,")
            if location:
                return location.title()
    return None

def set_reminder(message,seconds):
    def remind_task():
        time.sleep(seconds)
        reminder_queue.put(message)
    speak(f"Okay! I will remind you to {message} in {seconds} seconds.")
    threading.Thread(target=remind_task,daemon=True).start()
    

def extract_reminder(command):
    parts=command.lower().split(' in ')
    if len(parts)!=2:
        return None,None
    message=parts[0].replace("remind me to","").strip()
    duration=parts[1].split()
    if len(duration)!=2:
        return None,None
    number_text=duration[0]
    unit=duration[1]
    if not number_text.isdigit() or not message:
        return None,None
    number=int(number_text)
    if unit in ["second","seconds"]:
        seconds=number
    elif unit in ["minute","minutes"]:
        seconds=number*60
    elif unit in ["hour","hours"]:
        seconds=number*3600
    else:
        return None,None
    return message,seconds

def get_news(topic="general"):
    url="https://newsapi.org/v2/top-headlines"
    params={
        "category": topic,
        "language":"en",
        "pageSize":5,
        "apiKey":NEWS_API_KEY
    }
    response=requests.get(url,params=params)
    response.raise_for_status()
    news_data=response.json()
    articles=news_data["articles"]
    if not articles:
        speak("Sorry, no news articles were found")
        return
    for article in articles:
        headline=article["title"]
        speak(headline)

def get_country_news(country,category=None):
    url="https://newsapi.org/v2/everything"
    query=country
    if category:
        query=f"{category} AND {country}"
    params={
        "q":query,
        "language":"en",
        "sortBy":"publishedAt",
        "pageSize":5,
        "apiKey":NEWS_API_KEY
    }
    response=requests.get(url,params=params)
    response.raise_for_status()
    new_data=response.json()
    articles=new_data["articles"]
    if not articles:
        if category:
            speak(f"Sorry, no {category} news found in {country}.")
        else:
            speak(f"Sorry, no news found about {country}.")
        return
    for article in articles:
        speak(article["title"])

def get_wikipedia_info(query):
    try:
        result=wikipedia.summary(query,sentences=3)
        speak(result)
    except wikipedia.exceptions.DisambiguationError as e:
        speak("This topic has multiple meanings.Please be more specific")
    except wikipedia.exceptions.PageError:
        speak("Sorry,I could not find information about that topic")
    except requests.exceptions.RequestException:
        speak("Sorry, there was a network problem.")    


speak("Hii, Say something")
while True:
    user_input = listen()

    try:
        check_time=time.time()
        message=reminder_queue.get_nowait()
        print("Queue delay:", time.time() - check_time)
        speak(f"Reminder! {message}")
    except queue.Empty:
        pass

    if user_input is not None:
        should_continue=process_command(user_input)
        if not should_continue:
            break



