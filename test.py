import os
import sys
import time
import threading
import queue
import warnings
import ctypes
import re
import speech_recognition as sr
import edge_tts
from google import genai
from google.genai import types

# Отключаем спам в консоли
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

# Путь к твоему 15-секундному образцу из фильма (на будущее)
VOICE_REFERENCE = os.path.abspath("jarvis_voice.wav")

audio_queue = queue.Queue()       
speech_queue = queue.Queue()      
is_jarvis_speaking = False

def run_edge_tts(text, filename):
    """Генерация временного голоса (пока мы не обучили локальный)"""
    import asyncio
    communicate = edge_tts.Communicate(text, "ru-RU-DmitryNeural")
    asyncio.run(communicate.save(filename))

def tts_streaming_worker():
    """Фоновый проигрыватель предложений"""
    global is_jarvis_speaking
    while True:
        text_chunk = speech_queue.get()
        if text_chunk == "STOP_SIGNAL":
            speech_queue.queue.clear()
            continue
            
        try:
            filename = os.path.abspath(f"chunk_{threading.get_ident()}.mp3")
            
            # --- ЗДЕСЬ БУДЕТ НАША ЛОКАЛЬНАЯ НЕЙРОСЕТЬ КЛОНИРОВАНИЯ ---
            # Когда закинешь файл jarvis_voice.wav, мы заменим это на локальный генератор
            run_edge_tts(text_chunk, filename)
            # --------------------------------------------------------
            
            is_jarvis_speaking = True
            
            # Играем нативно через Windows MCI
            ctypes.windll.winmm.mciSendStringW(f'open "{filename}" type mpegvideo alias j_chunk', None, 0, 0)
            ctypes.windll.winmm.mciSendStringW('play j_chunk', None, 0, 0)
            
            status_buffer = ctypes.create_unicode_buffer(64)
            while is_jarvis_speaking:
                ctypes.windll.winmm.mciSendStringW('status j_chunk mode', status_buffer, 64, 0)
                if status_buffer.value != "playing":
                    break
                time.sleep(0.02)
                
            ctypes.windll.winmm.mciSendStringW('stop j_chunk', None, 0, 0)
            ctypes.windll.winmm.mciSendStringW('close j_chunk', None, 0, 0)
            
            if os.path.exists(filename):
                try: os.remove(filename)
                except Exception: pass
                
        except Exception as e:
            print(f"Ошибка потоковой озвучки: {e}")
            
        is_jarvis_speaking = False

threading.Thread(target=tts_streaming_worker, daemon=True).start()

def speak(text):
    speech_queue.put(text)

def stop_speaking():
    """Экстренная остановка воспроизведения"""
    global is_jarvis_speaking
    is_jarvis_speaking = False
    speech_queue.put("STOP_SIGNAL")
    ctypes.windll.winmm.mciSendStringW('stop j_chunk', None, 0, 0)
    ctypes.windll.winmm.mciSendStringW('close j_chunk', None, 0, 0)
    print("🤫 [Джарвис прерван пользователем]")

def ask_gemini_stream(user_message):
    """Потоковая генерация ответа ИИ"""
    global chat_history
    safe_message = user_message.encode('utf-8', errors='ignore').decode('utf-8')
    chat_history.append(types.Content(role="user", parts=[types.Part.from_text(text=safe_message)]))
    
    print("🤖 Джарвис: ", end="", flush=True)
    try:
        response_stream = client.models.generate_content_stream(
            model='gemini-3.6-flash',
            contents=chat_history,
            config=types.GenerateContentConfig(system_instruction=SYSTEM_INSTRUCTION, max_output_tokens=800, temperature=0.7)
        )
        
        full_response = ""
        current_sentence = ""
        
        for chunk in response_stream:
            text_part = chunk.text
            print(text_part, end="", flush=True)
            full_response += text_part
            current_sentence += text_part
            
            if any(mark in text_part for mark in ['.', '!', '?', '\n']):
                sentences = re.split(r'(?<=[.!?\n])\s+', current_sentence)
                for s in sentences[:-1]:
                    if s.strip():
                        speak(s.strip())
                current_sentence = sentences[-1]
                
        if current_sentence.strip():
            speak(current_sentence.strip())
            
        print()
        chat_history.append(types.Content(role="model", parts=[types.Part.from_text(text=full_response)]))
    except Exception as e:
        print(f"\nСэр, возникла ошибка при обращении к серверу: {e}")

def audio_callback(recognizer, audio):
    """Идеальный, легкий фоновый обработчик PyAudio"""
    try:
        user_speech = recognizer.recognize_google(audio, language="ru-RU").lower()
        audio_queue.put(user_speech)
    except sr.UnknownValueError:
        pass
    except Exception as e:
        print(f"Ошибка фонового прослушивания: {e}")

# 3. Главная логика
if __name__ == "__main__":
    r = sr.Recognizer()
    m = sr.Microphone()
    
    # Сверхчувствительная настройка микрофона под тихую речь
    r.dynamic_energy_threshold = True
    r.energy_threshold = 250 
    
    print("🔧 Калибровка микрофона под фоновый шум...")
    with m as source:
        r.adjust_for_ambient_noise(source, duration=1)
        
    speak("Переход на протоколы версии 3.11 завершен успешно. Я готов к калибровке голоса, сэр.")
    
    # Железобетонный фоновый поток, который теперь работает БЕЗ ошибок, благодаря PyAudio!
    r.listen_in_background(m, audio_callback, phrase_time_limit=10)
    print("🔓 Сверхчувствительное фоновое прослушивание запущено...")
    
    while True:
        if not audio_queue.empty():
            phrase = audio_queue.get()
            print(f"\n📡 Лог перехвата звука: {phrase}")
            
            if "стоп" in phrase or "хватит" in phrase or "замолчи" in phrase:
                stop_speaking()
                continue
            
            if "джарвис" in phrase:
                stop_speaking()
                print("🔓 Активация!")
                clean_query = phrase.replace("джарвис", "").strip()
                if clean_query:
                    ask_gemini_stream(clean_query)
                else:
                    speak("Да, сэр? Я вас слушаю.")
                    
        time.sleep(0.1)
