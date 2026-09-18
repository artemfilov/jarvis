# JARVIS 2.1 FULL

Локальный голосовой ассистент на Python с Gemini Live, памятью, Function Calling, DSP, openWakeWord и Faster-Whisper.

## Возможности

- Gemini Live — диалоговый интеллект и генерация ответа.
- Faster-Whisper — локальное распознавание русской речи.
- openWakeWord — обнаружение ключевой фразы.
- SQLite + FTS5 — долговременная память и поиск.
- JSONL — постоянная история разговоров.
- Long-term facts — сохранение важных фактов.
- Context builder — сборка контекста из истории и памяти.
- Function Calling — разрешённые локальные действия Windows.
- DSP — 3-band EQ, compressor и limiter.
- State machine — STANDBY / ACTIVE / CONVERSATION / SLEEP / SHUTDOWN.
- Automatic reconnect для Gemini Live.
- Idle timeout и pre-roll.
- Half-duplex для защиты от самопрослушивания через колонки.
- Console commands: `/history`, `/search`, `/memory`, `/clear`, `/quit`.
- Windows tools: открытие URL, запуск разрешённых приложений, папок, системная информация, громкость и блокировка Windows.

---

## 1. Архитектура

Основной поток:

```text
Микрофон
   ↓
openWakeWord
   ↓
Faster-Whisper
   ↓
Gemini Live
   ├─ Function Calling
   ├─ Memory / Context
   └─ ответ
   ↓
Audio Output
   ↓
DSP
   ↓
Динамики / наушники
```

Память:

```text
Диалог
 ├─ data/conversation.jsonl
 ├─ data/jarvis_memory.db
 └─ long-term facts
```

---

## 2. Требования

Основная платформа:

- Windows 10/11
- Python 3.11 x64
- рабочий микрофон
- динамики или наушники
- Gemini API key

Текущий Python проекта:

```text
C:\Users\fils\AppData\Local\Python\pythoncore-3.11-64\python.exe
```

Если Python установлен иначе — адаптируйте команды.

---

## 3. Структура проекта

```text
JARVIS/
├── jarvis_main.py
├── README.md
├── requirements_jarvis_openwakeword_whisper.txt
├── .env
├── models/
│   └── jarvis.onnx
└── data/
    ├── conversation.jsonl
    └── jarvis_memory.db
```

`models/jarvis.onnx` нужен только при использовании собственной wake-word модели.

---

## 4. Установка

PowerShell:

```powershell
cd C:\Users\fils\Desktop\JARVIS
```

Проверка Python:

```powershell
& "C:\Users\fils\AppData\Local\Python\pythoncore-3.11-64\python.exe" --version
```

Установка зависимостей:

```powershell
& "C:\Users\fils\AppData\Local\Python\pythoncore-3.11-64\python.exe" -m pip install -r .\requirements_jarvis_openwakeword_whisper.txt
```

Важно: устанавливайте и запускайте JARVIS одним и тем же Python, чтобы не получить ситуацию, когда `pip` ставит пакет в другой интерпретатор.

---

## 5. Проверка зависимостей

```powershell
& "C:\Users\fils\AppData\Local\Python\pythoncore-3.11-64\python.exe" -c "import faster_whisper; print('FASTER-WHISPER OK')"
```

```powershell
& "C:\Users\fils\AppData\Local\Python\pythoncore-3.11-64\python.exe" -c "import openwakeword; print('OPENWAKEWORD OK')"
```

```powershell
& "C:\Users\fils\AppData\Local\Python\pythoncore-3.11-64\python.exe" -c "import dotenv; print('DOTENV OK')"
```

```powershell
& "C:\Users\fils\AppData\Local\Python\pythoncore-3.11-64\python.exe" -c "import google.genai; print('GEMINI SDK OK')"
```

---

## 6. Настройка `.env`

Создайте:

```text
C:\Users\fils\Desktop\JARVIS\.env
```

Пример:

```env
GEMINI_API_KEY=YOUR_GEMINI_API_KEY

OPENWAKEWORD_MODEL_PATH=
OPENWAKEWORD_INFERENCE=onnx
OPENWAKEWORD_THRESHOLD=0.72
OPENWAKEWORD_VAD_THRESHOLD=0.0
OPENWAKEWORD_COOLDOWN=2.0

JARVIS_WHISPER_MODEL=base
JARVIS_WHISPER_DEVICE=cpu
JARVIS_WHISPER_COMPUTE_TYPE=int8
JARVIS_WHISPER_LANGUAGE=ru
JARVIS_WHISPER_BEAM_SIZE=1
JARVIS_WHISPER_VAD=1

JARVIS_STT_START_RMS=550
JARVIS_STT_SILENCE_RMS=400
JARVIS_STT_END_SILENCE=0.75
JARVIS_STT_MIN_SPEECH=0.18
JARVIS_STT_MAX_SECONDS=18
JARVIS_STT_PRE_ROLL_SECONDS=0.20

JARVIS_IDLE_SECONDS=12
JARVIS_PRE_ROLL_SECONDS=1.0
JARVIS_WAKE_DISABLED=0
JARVIS_VOICE=Puck
```

`.env` не следует публиковать в GitHub или отправлять другим людям.

Если API-ключ когда-либо оказался в открытом доступе, его следует перевыпустить.

---

## 7. Faster-Whisper

Faster-Whisper отвечает за локальное распознавание речи.

Текущая конфигурация:

```env
JARVIS_WHISPER_MODEL=base
JARVIS_WHISPER_DEVICE=cpu
JARVIS_WHISPER_COMPUTE_TYPE=int8
JARVIS_WHISPER_LANGUAGE=ru
JARVIS_WHISPER_BEAM_SIZE=1
JARVIS_WHISPER_VAD=1
```

При первом запуске модель скачивается и кэшируется.

Ожидаемый лог:

```text
[STT] loading Faster-Whisper | model=base | device=cpu | compute=int8
[STT] Faster-Whisper ready
```

Для теста на более слабом CPU можно попробовать:

```env
JARVIS_WHISPER_MODEL=tiny
```

`base` обычно используется как более качественный вариант, а `tiny` — как вариант с меньшей задержкой.

---

## 8. openWakeWord

openWakeWord отвечает за обнаружение wake word.

Это отдельный слой от STT:

```text
openWakeWord → "нужно ли просыпаться?"
Faster-Whisper → "что сказал пользователь?"
```

### Тестовая модель

Если:

```env
OPENWAKEWORD_MODEL_PATH=
```

JARVIS пытается использовать стандартную модель `hey_jarvis_v0.1`, если она доступна.

Для теста можно сказать:

```text
Hey Jarvis
```

Это не русская модель для слова:

```text
Джарвис
```

---

## 9. Собственный русский wake word

Для полноценного:

```text
Джарвис
```

нужна совместимая пользовательская модель openWakeWord.

Например:

```text
models/jarvis.onnx
```

В `.env`:

```env
OPENWAKEWORD_MODEL_PATH=models/jarvis.onnx
```

Файл должен физически существовать:

```text
C:\Users\fils\Desktop\JARVIS\models\jarvis.onnx
```

Если путь указан, а файла нет, JARVIS завершится с:

```text
FATAL: OPENWAKEWORD_MODEL_PATH не найден
```

Для временного теста без собственной модели снова используйте:

```env
OPENWAKEWORD_MODEL_PATH=
```

---

## 10. Запуск

```powershell
cd C:\Users\fils\Desktop\JARVIS

& "C:\Users\fils\AppData\Local\Python\pythoncore-3.11-64\python.exe" .\jarvis_main.py
```

При нормальном старте ожидается примерно:

```text
JARVIS 2.1 FULL
Gemini Live | Memory | Function Calling | DSP | openWakeWord | Faster-Whisper

STANDBY -> ACTIVE -> CONVERSATION -> STANDBY

History turns: ...
History file:  C:\Users\fils\Desktop\JARVIS\data\conversation.jsonl
Memory DB:     C:\Users\fils\Desktop\JARVIS\data\jarvis_memory.db
Idle timeout:  12s
Wake word:     ENABLED
STT model:     base (cpu/int8)
```

---

## 11. Первый тест

Сначала проверьте всю цепочку на стандартной wake-word модели.

В `.env`:

```env
OPENWAKEWORD_MODEL_PATH=
```

Запустите JARVIS.

Затем:

```text
Hey Jarvis
```

После пробуждения:

```text
Привет, Джарвис. Расскажи коротко, что ты умеешь.
```

Проверьте STT:

```text
Джарвис, сколько будет двадцать семь умножить на восемь?
```

Проверьте локальное действие:

```text
Джарвис, открой YouTube.
```

---

## 12. Состояния

JARVIS использует state machine:

```text
STANDBY
ACTIVE
CONVERSATION
SLEEP
SHUTDOWN
```

Типичный цикл:

```text
STANDBY
  ↓
wake word
  ↓
ACTIVE
  ↓
речь пользователя
  ↓
CONVERSATION
  ↓
ответ
  ↓
STANDBY
```

Idle timeout:

```env
JARVIS_IDLE_SECONDS=12
```

---

## 13. Half-duplex

По умолчанию JARVIS работает в half-duplex.

Пока JARVIS говорит, микрофон не используется для новой команды. Это предотвращает ситуацию, когда голос JARVIS через колонки попадает обратно в микрофон.

Для полноценного barge-in:

```text
JARVIS говорит
+
пользователь говорит одновременно
```

желательно использовать наушники или AEC.

---

## 14. Память

Локальные данные:

```text
data/conversation.jsonl
data/jarvis_memory.db
```

`conversation.jsonl` — постоянная история.

`jarvis_memory.db` — SQLite-память с FTS5-поиском и сохранением долгосрочных фактов.

При старте JARVIS показывает количество сохранённых history turns.

---

## 15. Context Builder

Контекст Gemini формируется из нескольких источников:

- последние сообщения;
- релевантная история;
- сохранённые факты;
- долговременная память.

Это позволяет сохранять полезный контекст без бесконечного роста одного запроса.

---

## 16. Function Calling и Windows tools

Gemini может использовать разрешённые локальные функции.

В проекте предусмотрены:

```text
open_url
launch_app
open_folder
get_system_status
set_volume
lock_windows
```

Для приложений и URL используются локальные alias-таблицы проекта.

---

## 17. Console commands

Доступны:

```text
/history
/search
/memory
/clear
/quit
```

Они позволяют работать с историей и памятью непосредственно из консоли.

---

## 18. DSP

Аудиовыход проходит через:

```text
3-band EQ
   ↓
Compressor
   ↓
Limiter
   ↓
Output
```

DSP предназначен для более стабильного и приятного звучания голоса.

DSP не является эхоподавлением.

---

## 19. Reconnect

При временном сбое Gemini Live JARVIS предусматривает автоматическое переподключение.

Локальная память и история сохраняются отдельно от Live-соединения.

---

## 20. Endpointing

Основные параметры определения начала/конца речи:

```env
JARVIS_STT_START_RMS=550
JARVIS_STT_SILENCE_RMS=400
JARVIS_STT_END_SILENCE=0.75
JARVIS_STT_MIN_SPEECH=0.18
JARVIS_STT_MAX_SECONDS=18
JARVIS_STT_PRE_ROLL_SECONDS=0.20
```

Если JARVIS слишком рано обрывает фразу, увеличьте:

```env
JARVIS_STT_END_SILENCE
```

Если слишком долго ждёт окончания речи — уменьшите.

Точные значения зависят от микрофона и уровня шума.

---

## 21. Производительность

Основная воспринимаемая задержка обычно формируется из:

```text
STT
+
Gemini Live
+
audio output
```

Wake-word детектор является отдельным лёгким постоянно работающим слоем.

Для CPU можно начать с:

```env
JARVIS_WHISPER_MODEL=tiny
JARVIS_WHISPER_DEVICE=cpu
JARVIS_WHISPER_COMPUTE_TYPE=int8
JARVIS_WHISPER_BEAM_SIZE=1
```

Для более высокого качества:

```env
JARVIS_WHISPER_MODEL=base
```

Для мощной GPU-системы Faster-Whisper можно отдельно перевести на GPU-конфигурацию.

---

## 22. Типичные ошибки

### `OPENWAKEWORD_MODEL_PATH не найден`

Если видите:

```text
FATAL: OPENWAKEWORD_MODEL_PATH не найден:
C:\Users\fils\Desktop\JARVIS\models\jarvis.onnx
```

значит `.env` указывает на модель, которой нет.

Для теста:

```env
OPENWAKEWORD_MODEL_PATH=
```

Для собственной модели:

```text
models/jarvis.onnx
```

должен существовать.

### `ModuleNotFoundError`

Установите зависимости именно тем Python, которым запускаете JARVIS:

```powershell
& "C:\Users\fils\AppData\Local\Python\pythoncore-3.11-64\python.exe" -m pip install -r .\requirements_jarvis_openwakeword_whisper.txt
```

### Whisper долго загружается

Первый запуск может занимать больше времени из-за загрузки модели. После этого она кэшируется.

Ищите:

```text
[STT] Faster-Whisper ready
```

### JARVIS слышит собственный голос

Используйте наушники либо оставьте half-duplex. Для full-duplex потребуется нормальное AEC.

### «Джарвис» не будит

Проверьте, какая модель задана:

```env
OPENWAKEWORD_MODEL_PATH=
```

Стандартная `hey_jarvis_v0.1` не является русской моделью для произношения «Джарвис».

---

## 23. Безопасность

Не храните API key в:

```text
jarvis_main.py
```

Используйте:

```text
.env
```

Рекомендуемый `.gitignore`:

```gitignore
.env
__pycache__/
*.pyc
data/
models/
.venv/
venv/
```

Не публикуйте API key.

Если ключ был опубликован, его следует перевыпустить.

---

## 24. Изменение `.env`

После изменения `.env` перезапустите JARVIS:

```text
Ctrl+C
```

затем:

```powershell
& "C:\Users\fils\AppData\Local\Python\pythoncore-3.11-64\python.exe" .\jarvis_main.py
```

---

## 25. Рекомендуемый порядок тестирования

Проверяйте систему по слоям:

```text
1. Python
2. dependencies
3. .env
4. Faster-Whisper
5. openWakeWord
6. microphone
7. Gemini Live
8. audio output
9. memory
10. Function Calling
11. custom Russian wake word
```

Не меняйте сразу несколько компонентов — так проще найти источник ошибки.

---

## 26. Быстрый чек-лист

Перед запуском:

```text
[ ] Python 3.11 x64
[ ] dependencies установлены
[ ] .env существует
[ ] GEMINI_API_KEY задан
[ ] микрофон работает
[ ] динамики/наушники работают
[ ] Faster-Whisper загружается
[ ] openWakeWord модель доступна
```

Для собственной русской wake word:

```text
[ ] models/jarvis.onnx существует
[ ] OPENWAKEWORD_MODEL_PATH=models/jarvis.onnx
```

---

## 27. Концепция проекта

JARVIS разделяет задачи:

```text
openWakeWord
    ↓
«Ты позвал JARVIS?»

Faster-Whisper
    ↓
«Что сказал пользователь?»

Gemini Live
    ↓
«Что ответить и какое разрешённое действие выполнить?»

Memory
    ↓
«Что важно помнить?»

DSP
    ↓
«Как воспроизвести голос?»
```

Благодаря разделению компонентов можно менять wake-word модель, STT или отдельные настройки, не переписывая всю систему.

---

## 28. Текущий pipeline

```text
                ┌──────────────────┐
                │     МИКРОФОН     │
                └────────┬─────────┘
                         │
                         ▼
                ┌──────────────────┐
                │  openWakeWord    │
                └────────┬─────────┘
                         │
                    wake detected
                         │
                         ▼
                ┌──────────────────┐
                │ Faster-Whisper   │
                │       ru         │
                └────────┬─────────┘
                         │
                        text
                         │
                         ▼
              ┌──────────────────────┐
              │     Gemini Live      │
              │                      │
              │ reasoning / tools    │
              └─────────┬────────────┘
                        │
                   audio response
                        │
                        ▼
              ┌──────────────────────┐
              │         DSP          │
              │ EQ / Compressor /    │
              │ Limiter              │
              └─────────┬────────────┘
                        │
                        ▼
                     OUTPUT
```

Параллельно диалог сохраняется в:

```text
conversation.jsonl
SQLite memory
FTS5
long-term facts
```

---

## 29. Принцип разработки

Сначала добейтесь стабильной работы базового pipeline:

```text
Wake → STT → Gemini → Audio
```

После этого добавляйте/настраивайте:

```text
Memory
Tools
DSP
Reconnect
Custom wake word
```

Так диагностика остаётся простой, а отдельные компоненты можно заменять независимо.

---

## License / Notice

README описывает текущую конфигурацию JARVIS 2.1 FULL и предназначен для установки, настройки, запуска и диагностики проекта.
