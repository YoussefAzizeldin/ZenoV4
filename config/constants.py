"""Application-wide constants."""

# App Info
APP_NAME = "Zeno"
APP_VERSION = "0.1.0"
APP_AUTHOR = "Your Name"
APP_DESCRIPTION = "A Jarvis-like AI desktop assistant"

# Database
DEFAULT_DB_PATH = "zeno_data.db"
DB_ECHO = False

# Conversation Settings
MAX_CONVERSATION_HISTORY = 50  # Keep last N messages in memory
CONTEXT_WINDOW = 10  # Messages to consider for context

# Voice Settings
DEFAULT_TTS_RATE = 150
DEFAULT_STT_LANGUAGE = "en-US"
SPEECH_TIMEOUT = 10  # seconds

# Reminder Settings
REMINDER_CHECK_INTERVAL = 60  # seconds
DEFAULT_TIMEZONE = "UTC"

# UI Settings
DEFAULT_THEME = "dark"
DEFAULT_WINDOW_WIDTH = 1200
DEFAULT_WINDOW_HEIGHT = 800

# Task Settings
MAX_TASKS_DISPLAY = 20
TASK_ARCHIVE_DAYS = 90  # Auto-archive old tasks

# Logging
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_FILE = "zeno.log"
LOG_LEVEL = "INFO"

# Performance
MESSAGE_PROCESS_TIMEOUT = 30  # seconds
MAX_CONCURRENT_REQUESTS = 3

# Feature Flags (for gradual rollout)
ENABLE_VOICE_INPUT = True
ENABLE_VOICE_OUTPUT = True
ENABLE_TASKS = True
ENABLE_REMINDERS = True
ENABLE_INTEGRATIONS = False  # Preparation for Phase 7
