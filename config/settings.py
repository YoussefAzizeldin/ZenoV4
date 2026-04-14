"""Settings management - loads environment variables and provides defaults."""
import os
from pathlib import Path
from dotenv import load_dotenv


class Settings:
    """Centralized settings management from environment variables."""

    def __init__(self):
        """Initialize settings from .env file and environment."""
        # Load .env file if it exists
        env_path = Path(__file__).parent.parent / ".env"
        if env_path.exists():
            load_dotenv(env_path)

    # === API Keys ===
    @property
    def openai_api_key(self) -> str:
        return os.getenv("OPENAI_API_KEY", "")

    @property
    def anthropic_api_key(self) -> str:
        return os.getenv("ANTHROPIC_API_KEY", "")

    # === Local LLM (Ollama) ===
    @property
    def ollama_base_url(self) -> str:
        return os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

    @property
    def ollama_model(self) -> str:
        return os.getenv("OLLAMA_MODEL", "deepseek-r1:7b")

    # === LLM Configuration ===
    @property
    def llm_provider(self) -> str:
        """Options: anthropic, claude, ollama, openai"""
        return os.getenv("LLM_PROVIDER", "anthropic")

    @property
    def llm_model(self) -> str:
        return os.getenv("LLM_MODEL", "claude-opus-4-1")

    @property
    def llm_temperature(self) -> float:
        return float(os.getenv("LLM_TEMPERATURE", 0.7))

    @property
    def llm_max_tokens(self) -> int:
        return int(os.getenv("LLM_MAX_TOKENS", 2000))

    # === Application ===
    @property
    def app_name(self) -> str:
        return os.getenv("APP_NAME", "Zeno")

    @property
    def app_version(self) -> str:
        return os.getenv("APP_VERSION", "0.1.0")

    @property
    def debug_mode(self) -> bool:
        return os.getenv("DEBUG_MODE", "false").lower() == "true"

    @property
    def log_level(self) -> str:
        return os.getenv("LOG_LEVEL", "INFO")

    # === Speech Settings ===
    @property
    def speech_provider(self) -> str:
        """Options: system, google, azure"""
        return os.getenv("SPEECH_PROVIDER", "system")

    @property
    def tts_voice(self) -> str:
        return os.getenv("TTS_VOICE", "default")

    @property
    def tts_rate(self) -> int:
        return int(os.getenv("TTS_RATE", 150))

    @property
    def stt_language(self) -> str:
        return os.getenv("STT_LANGUAGE", "en-US")

    # === Database ===
    @property
    def database_url(self) -> str:
        """SQLAlchemy database URL."""
        return os.getenv("DATABASE_URL", "sqlite:///zeno_data.db")

    @property
    def database_echo(self) -> bool:
        """Log all SQL queries if true."""
        return os.getenv("DATABASE_ECHO", "false").lower() == "true"

    # === Task & Reminder ===
    @property
    def timezone(self) -> str:
        return os.getenv("TIMEZONE", "UTC")

    @property
    def reminder_check_interval(self) -> int:
        """Seconds between reminder checks."""
        return int(os.getenv("REMINDER_CHECK_INTERVAL", 60))

    # === UI Settings ===
    @property
    def theme(self) -> str:
        """Options: dark, light"""
        return os.getenv("THEME", "dark")

    @property
    def window_width(self) -> int:
        return int(os.getenv("WINDOW_WIDTH", 1200))

    @property
    def window_height(self) -> int:
        return int(os.getenv("WINDOW_HEIGHT", 800))

    # === Audio Settings ===
    @property
    def mic_device_index(self) -> int:
        """0 for default microphone."""
        return int(os.getenv("MIC_DEVICE_INDEX", 0))

    @property
    def speaker_device_index(self) -> int:
        """0 for default speaker."""
        return int(os.getenv("SPEAKER_DEVICE_INDEX", 0))

    # === Integration Keys (for future use) ===
    @property
    def google_calendar_api_key(self) -> str:
        return os.getenv("GOOGLE_CALENDAR_API_KEY", "")

    @property
    def gmail_api_key(self) -> str:
        return os.getenv("GMAIL_API_KEY", "")

    @property
    def discord_bot_token(self) -> str:
        return os.getenv("DISCORD_BOT_TOKEN", "")

    @property
    def whatsapp_api_key(self) -> str:
        return os.getenv("WHATSAPP_API_KEY", "")

    def validate(self) -> bool:
        """Validate critical settings are configured."""
        if self.llm_provider == "openai" and not self.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required when LLM_PROVIDER=openai")
        if self.llm_provider == "anthropic" and not self.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY is required when LLM_PROVIDER=anthropic")
        return True
