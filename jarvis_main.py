import os
import sys
import webbrowser
import time
import sounddevice as sd
import numpy as np
from scipy.io.wavfile import write
import speech_recognition as sr
import pyttsx3
from google import genai
from google.genai import types

# 1. Настройка бесплатного ИИ (Gemini)
API_KEY = "апи"

try:
    client = genai.Client(api_key=API_KEY)
except Exception as e:
    print(f"Ошибка инициализации API: {e}")
    sys.exit(1)
chat_history = []
SYSTEM_INSTRUCTION = (
    "Ты — Джарвис, высокоинтеллектуальный ИИ-ассистент Тони Старка. "
    "Отвечай вежливо, кратко (1-3 предложения), по делу и с легким благородным сарказмом. "
    "Обращайся к пользователю исключительно 'сэр'."
)

# 2. Настройка голоса (TTS)
engine = pyttsx3.init()
voices = engine.getProperty('voices')
for voice in voices:
    if "russian" in voice.name.lower() or "ru" in voice.id.lower():
        engine.setProperty('voice', voice.id)
        break
engine.setProperty('rate', 175)

def speak(text):
    """Озвучка текста голосом"""
    print(f"🤖 Джарвис: {text}")
    engine.say(text)
    engine.runAndWait()

def listen_and_record():
    """Запись звука без PyAudio и перевод в текст"""
    fs = 44100  # Частота дискретизации
    seconds = 4  # Сколько секунд слушать после запуска записи
    
    print("\n🎤 Слушаю (говорите)...")
    try:
        # Записываем аудио с микрофона в массив numpy
        myrecording = sd.rec(int(seconds * fs), samplerate=fs, channels=1, dtype='int16')
        sd.wait()  # Ждем окончания записи
        
        # Сохраняем во временный файл
        filename = 'temp_request.wav'
        write(filename, fs, myrecording)
        
        # Распознаем текст из файла
        r = sr.Recognizer()
        with sr.AudioFile(filename) as source:
            audio = r.record(source)
            
        # Удаляем временный файл, чтобы не копился мусор
        if os.path.exists(filename):
            os.remove(filename)
            
        query = r.recognize_google(audio, language="ru-RU")
        print(f"👤 Вы: {query}")
        return query.lower()
    except sr.UnknownValueError:
        return ""
    except Exception as e:
        print(f"Ошибка записи звука: {e}")
        return ""

def ask_gemini(user_message):
    """Отправка запроса в Gemini API"""
    global chat_history
    chat_history.append(types.Content(role="user", parts=[types.Part.from_text(text=user_message)]))
    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=chat_history,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                max_output_tokens=150,
                temperature=0.7
            )
        )
        chat_history.append(types.Content(role="model", parts=[types.Part.from_text(text=response.text)]))
        return response.text
    except Exception as e:
        return f"Сэр, возникла ошибка при обращении к серверу: {e}"

# 3. Главный цикл программы
if __name__ == "__main__":
    speak("Все системы запущены через резервные протоколы. Я готов, сэр.")
    
    while True:
        voice_input = listen_and_record()
        
        if "джарвис" in voice_input:
            clean_request = voice_input.replace("джарвис", "").strip()
            
            if "открой ютуб" in clean_request or "открой youtube" in clean_request:
                speak("Секунду, сэр. Открываю Ютуб.")
                webbrowser.open("https://youtube.com")
                
            elif "открой гугл" in clean_request or "открой google" in clean_request:
                speak("Выполняю. Открываю поисковик.")
                webbrowser.open("https://google.com")
                
            elif "выключись" in clean_request or "пока" in clean_request:
                speak("Завершаю работу систем. До свидания, сэр.")
                break
                
            elif clean_request:
                reply = ask_gemini(clean_request)
                speak(reply)
            else:
                speak("Да, сэр? Я вас слушаю.")
        
        time.sleep(0.1)
