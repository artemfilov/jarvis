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
import warnings
from gtts import gTTS
import os
import time

API_KEY = "AQ.Ab8RN6K_rWHzsI-KJ639jHE3JbnLw4fWgWMZjEiiPET5iJaQGQ"


warnings.filterwarnings('ignore')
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

# Ультимативный поиск русского голоса в системе
voices = engine.getProperty('voices')
ru_voice_found = False

for voice in voices:
    # Проверяем все возможные метки русского языка в системе
    if "russian" in voice.name.lower() or "ru" in voice.id.lower() or "russia" in voice.name.lower():
        engine.setProperty('voice', voice.id)
        ru_voice_found = True
        print(f"🎤 Выбран системный голос: {voice.name}")
        break

if not ru_voice_found and voices:
    engine.setProperty('voice', voices[0].id)
    print(f"⚠️ Русский голос не найден в Windows! Выбран дефолтный голос: {voices[0].name}")

engine.setProperty('rate', 180)  # Скорость речи (чуть быстрее стандартной)
engine.setProperty('volume', 1.0) # Громкость на максимум (от 0.0 до 1.0)


def speak(text):
    """Озвучка текста через gTTS с использованием системного плеера Windows"""
    print(f"🤖 Джарвис: {text}")
    try:
        filename = "jarvis_speech.mp3"
        
        # Если старый файл остался, удаляем его перед созданием нового
        if os.path.exists(filename):
            try:
                os.remove(filename)
            except Exception:
                pass
        
        # Генерируем аудиофайл на русском языке от Google
        tts = gTTS(text=text, lang='ru', slow=False)
        tts.save(filename)
        
        # Запускаем файл через стандартный проигрыватель Windows в фоновом режиме
        # Ключ /min запускает окно свернутым, чтобы оно не прыгало перед глазами
        os.system(f"start /min {filename}")
        
        # Даем немного времени файлу проиграться (примерно 0.12 секунды на один символ)
        # Это нужно, чтобы скрипт не включал микрофон, пока Джарвис еще говорит
        delay = max(2, len(text) * 0.12)
        time.sleep(delay)
            
    except Exception as e:
        print(f"❌ Ошибка озвучки gTTS: {e}")


def listen_and_record():
    """Запись звука без PyAudio и перевод в текст"""
    fs = 44100  
    seconds = 4  
    
    print("\n🎤 Слушаю (говорите)...")
    try:
        myrecording = sd.rec(int(seconds * fs), samplerate=fs, channels=1, dtype='int16')
        sd.wait() 
        
        filename = 'temp_request.wav'
        write(filename, fs, myrecording)
        
        r = sr.Recognizer()
        with sr.AudioFile(filename) as source:
            audio = r.record(source)
            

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
            model='gemini-3.6-flash',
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
