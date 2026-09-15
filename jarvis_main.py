import os
import sys
import time
import threading
import queue
import warnings
import miniaudio       
import sounddevice as sd      
import numpy as np            
from scipy.io.wavfile import write
import speech_recognition as sr
from gtts import gTTS
from google import genai
from google.genai import types
import ctypes
import os
import time
from gtts import gTTS

# Отключаем лишний спам и варнинги в консоли
warnings.filterwarnings("ignore")
os.environ["PYTHONIOENCODING"] = "utf-8"

# 1. Настройка бесплатного ИИ (Gemini)
API_KEY = "AQ.Ab8RN6K_rWHzsI-KJ639jHE3JbnLw4fWgWMZjEiiPET5iJaQGQ"

try:
    client = genai.Client(api_key=API_KEY)
except Exception as e:
    print(f"Ошибка инициализации API: {e}")
    sys.exit(1)

chat_history = []
SYSTEM_INSTRUCTION = (
    "Ты — Джарвис, высокоинтеллектуальный ИИ-ассистент Тони Старка. "
    "Отвечай развернуто, подробно, экспертно и по делу. Обращайся к пользователю исключительно 'сэр'."
)

# 2. Инициализация аудио и очередей
import miniaudio
import sounddevice as sd

# 2. Инициализация аудио и очередей
audio_queue = queue.Queue()
is_jarvis_speaking = False

def bg_speak(text):
    """Скрытая озвучка через нативный аудио-движок Windows (MCI) без окон и обрывов"""
    global is_jarvis_speaking
    print(f"🤖 Джарвис: {text}")
    try:
        filename = os.path.abspath("jarvis_speech.mp3")
        
        # Если старый файл остался, удаляем его
        if os.path.exists(filename):
            try: os.remove(filename)
            except Exception: pass
            
        # Генерируем аудиофайл от Google
        tts = gTTS(text=text, lang='ru', slow=False)
        tts.save(filename)
        
        is_jarvis_speaking = True
        
        # Открываем файл через системный интерфейс Windows (MCI)
        # Задаем ему внутреннее имя 'jarvis_audio'
        ctypes.windll.winmm.mciSendStringW(f'open "{filename}" type mpegvideo alias jarvis_audio', None, 0, 0)
        
        # Запускаем бесшумное фоновое воспроизведение
        ctypes.windll.winmm.mciSendStringW('play jarvis_audio', None, 0, 0)
        
        # Создаем буфер для проверки статуса плеера
        status_buffer = ctypes.create_unicode_buffer(64)
        
        # Цикл крутится, пока Джарвис говорит И пока плеер Windows выдает статус "playing"
        while is_jarvis_speaking:
            ctypes.windll.winmm.mciSendStringW('status jarvis_audio mode', status_buffer, 64, 0)
            if status_buffer.value != "playing":
                break
            time.sleep(0.05)
            
        # Мгновенно тушим звук (если мы прервали его командой "стоп")
        ctypes.windll.winmm.mciSendStringW('stop jarvis_audio', None, 0, 0)
        ctypes.windll.winmm.mciSendStringW('close jarvis_audio', None, 0, 0)
        
        is_jarvis_speaking = False
        
        # Удаляем временный файл, чтобы не копился кэш
        if os.path.exists(filename):
            try: os.remove(filename)
            except Exception: pass
            
    except Exception as e:
        print(f"❌ Ошибка озвучки MCI: {e}")
        is_jarvis_speaking = False



def speak(text):
    """Безопасный запуск озвучки в отдельном потоке"""
    threading.Thread(target=bg_speak, args=(text,), daemon=True).start()

def stop_speaking():
    """Мгновенная остановка речи через системный плеер MCI"""
    global is_jarvis_speaking
    if is_jarvis_speaking:
        import ctypes
        ctypes.windll.winmm.mciSendStringW('stop jarvis_audio', None, 0, 0)
        ctypes.windll.winmm.mciSendStringW('close jarvis_audio', None, 0, 0)
        is_jarvis_speaking = False
        print("🤫 [Джарвис прерван пользователем]")


def ask_gemini(user_message):
    """Запрос к Gemini ИИ с принудительной кодировкой UTF-8"""
    global chat_history
    
    # Защита от багов кодировки Windows: переводим строку в чистый utf-8 текст
    safe_message = user_message.encode('utf-8', errors='ignore').decode('utf-8')
    chat_history.append(types.Content(role="user", parts=[types.Part.from_text(text=safe_message)]))
    
    try:
        response = client.models.generate_content(
            model='gemini-3.6-flash',
            contents=chat_history,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                max_output_tokens=800,
                temperature=0.7
            )
        )
        response_text = response.text.encode('utf-8', errors='ignore').decode('utf-8')
        chat_history.append(types.Content(role="model", parts=[types.Part.from_text(text=response_text)]))
        return response_text
    except Exception as e:
        return f"Сэр, возникла ошибка при обращении к серверу: {e}"

def microphone_recorder():
    """Фоновый поток записи звука на sounddevice"""
    fs = 16000  
    r = sr.Recognizer()
    
    print("🔓 Фоновое прослушивание через sounddevice запущено...")
    
    while True:
        recording = sd.rec(int(5.5 * fs), samplerate=fs, channels=1, dtype='int16')
        sd.wait()
        
        temp_file = f"bg_chunk_{threading.get_ident()}.wav"
        write(temp_file, fs, recording)
        
        try:
            with sr.AudioFile(temp_file) as source:
                audio = r.record(source)
            text = r.recognize_google(audio, language="ru-RU").lower()
            if text.strip():
                audio_queue.put(text)
        except sr.UnknownValueError:
            pass  
        except Exception as e:
            print(f"Ошибка распознавания в потоке: {e}")
            
        if os.path.exists(temp_file):
            try: os.remove(temp_file)
            except Exception: pass

# 3. Главная логика
if __name__ == "__main__":
    speak("Все системы запущены локально. Я слушаю вас, сэр.")
    
    threading.Thread(target=microphone_recorder, daemon=True).start()
    active_mode = False
    
    while True:
        if not audio_queue.empty():
            phrase = audio_queue.get()
            print(f"📡 Лог перехвата звука: {phrase}")
            
            if "стоп" in phrase or "хватит" in phrase or "замолчи" in phrase:
                stop_speaking()
                active_mode = False
                continue
            
            if not active_mode:
                if "джарвис" in phrase:
                    stop_speaking()
                    print("🔓 Активация!")
                    active_mode = True
                    
                    clean_query = phrase.replace("джарвис", "").strip()
                    if clean_query:
                        reply = ask_gemini(clean_query)
                        speak(reply)
                        active_mode = False
                    else:
                        speak("Да, сэр? Я вас слушаю.")
            else:
                if phrase:
                    reply = ask_gemini(phrase)
                    speak(reply)
                active_mode = False
                
        time.sleep(0.1)
