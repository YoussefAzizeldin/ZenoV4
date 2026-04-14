"""
Settings Service - Manages application settings and persistence.

Handles:
- Loading/saving settings from database
- Default values
- Runtime updates
- Settings validation
"""
import json
from typing import Dict, Any, Optional

from database import DatabaseManager
from utils.logger import get_logger

logger = get_logger(__name__)


class SettingsService:
    """Service for managing application settings."""

    # Default settings
    DEFAULTS = {
        "region": "UAE",
        "mic_device_index": 0,
        "speaker_device_index": 0,
        "tts_enabled": True,
        "tts_voice_id": "",
        "stt_enabled": True,
        "debug_logging": False,
        "whatsapp_enabled": False,
        "whatsapp_token": "",
        "discord_enabled": False,
        "discord_token": "",
        "discord_channel": "",
        "theme": "dark",
        "window_width": 1200,
        "window_height": 800,
    }

    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        """Initialize settings service."""
        self.db_manager = db_manager or DatabaseManager()
        self._settings_cache: Dict[str, Any] = {}
        self._load_settings()
        logger.info("Settings service initialized")

    def _load_settings(self) -> None:
        """Load settings from database."""
        try:
            # Get all settings from database
            session = self.db_manager.get_db_session()
            settings = {}
            try:
                from database.models import Setting
                db_settings = session.query(Setting).all()
                for setting in db_settings:
                    try:
                        settings[setting.key] = json.loads(setting.value)
                    except (json.JSONDecodeError, TypeError):
                        settings[setting.key] = setting.value
            finally:
                session.close()

            # Merge with defaults
            self._settings_cache = self.DEFAULTS.copy()
            self._settings_cache.update(settings)
            logger.debug(f"Loaded {len(settings)} settings from database")
        except Exception as e:
            logger.warning(f"Failed to load settings from database: {e}, using defaults")
            self._settings_cache = self.DEFAULTS.copy()

    def get(self, key: str, default: Any = None) -> Any:
        """Get a setting value."""
        return self._settings_cache.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """Set a setting value and persist to database."""
        self._settings_cache[key] = value

        try:
            session = self.db_manager.get_db_session()
            try:
                from database.models import Setting
                # Convert value to JSON string
                value_str = json.dumps(value) if not isinstance(value, str) else value

                # Upsert setting
                setting = session.query(Setting).filter(Setting.key == key).first()
                if setting:
                    setting.value = value_str
                else:
                    setting = Setting(key=key, value=value_str)
                    session.add(setting)
                session.commit()
                logger.debug(f"Setting saved: {key} = {value}")
            finally:
                session.close()
        except Exception as e:
            logger.error(f"Failed to save setting {key}: {e}")

    def get_all(self) -> Dict[str, Any]:
        """Get all settings."""
        return self._settings_cache.copy()

    def reset_to_defaults(self) -> None:
        """Reset all settings to defaults."""
        self._settings_cache = self.DEFAULTS.copy()
        try:
            session = self.db_manager.get_db_session()
            try:
                from database.models import Setting
                session.query(Setting).delete()  # Clear all settings
                session.commit()
                logger.info("All settings reset to defaults")
            finally:
                session.close()
        except Exception as e:
            logger.error(f"Failed to reset settings: {e}")

    def validate(self) -> bool:
        """Validate current settings."""
        # Add validation logic here if needed
        return True