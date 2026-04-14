"""
Speech Service - Handles speech recognition and text-to-speech.

Features:
- Speech-to-text using SpeechRecognition
- Text-to-speech using pyttsx3 (offline)
- Audio device enumeration and selection
- Non-blocking audio operations
"""
import asyncio
import threading
from typing import Optional, Callable, List, Dict, Any

import speech_recognition as sr
import pyttsx3

from config import settings
from utils.logger import get_logger

logger = get_logger(__name__)


class SpeechToTextService:
    """Speech recognition service."""

    def __init__(self, device_index: int = 0):
        """Initialize speech-to-text service."""
        self.recognizer = sr.Recognizer()
        self.device_index = device_index
        self.microphone = sr.Microphone(device_index=device_index)
        self.language = settings.stt_language
        logger.info(f"SpeechToText service initialized (device: {device_index}, language: {self.language})")

    @staticmethod
    def get_available_microphones() -> List[Dict[str, Any]]:
        """
        Get list of available microphone devices.
        
        Returns:
            List of dicts with device info (index, name)
        """
        try:
            devices = []
            for index, name in enumerate(sr.Microphone.list_microphone_indexes()):
                try:
                    # Verify device is actually available
                    mic = sr.Microphone(device_index=index)
                    with mic as source:
                        pass
                    devices.append({
                        "index": index,
                        "name": sr.Microphone.list_microphone_indexes()[index] if index < len(sr.Microphone.list_microphone_indexes()) else f"Microphone {index}",
                        "available": True
                    })
                except Exception:
                    devices.append({
                        "index": index,
                        "name": f"Microphone {index} (unavailable)",
                        "available": False
                    })
            
            if not devices:
                # Fallback: at least return default
                devices.append({
                    "index": 0,
                    "name": "Default",
                    "available": True
                })
            
            logger.info(f"Found {len(devices)} microphone(s)")
            return devices
        except Exception as e:
            logger.warning(f"Error enumerating microphones: {e}")
            return [{"index": 0, "name": "Default", "available": True}]

    def set_device(self, device_index: int) -> bool:
        """
        Switch to a different microphone device.
        
        Args:
            device_index: Index of the device to use
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            self.device_index = device_index
            self.microphone = sr.Microphone(device_index=device_index)
            logger.info(f"Switched to microphone device {device_index}")
            return True
        except Exception as e:
            logger.error(f"Failed to set microphone device {device_index}: {e}")
            return False

    async def recognize(
        self,
        timeout: int = 10,
        phrase_time_limit: int = 25
    ) -> Optional[str]:
        """
        Recognize speech from microphone.
        
        Args:
            timeout: Seconds to wait for speech to start
            phrase_time_limit: Max seconds for a single phrase
        
        Returns:
            str: Recognized text, or None if no speech detected
        """
        try:
            # Run in thread pool to avoid blocking
            with self.microphone as source:
                logger.debug("Listening for audio...")
                audio = await asyncio.to_thread(
                    self.recognizer.listen,
                    source,
                    timeout=timeout,
                    phrase_time_limit=phrase_time_limit
                )

            # Recognize speech
            text = await asyncio.to_thread(
                self.recognizer.recognize_google,
                audio,
                language=self.language
            )

            logger.info(f"Speech recognized: {text}")
            return text

        except sr.UnknownValueError:
            logger.warning("Could not understand audio")
            return None
        except sr.RequestError as e:
            logger.error(f"Speech recognition error: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error in speech recognition: {e}")
            return None

    def is_available(self) -> bool:
        """Check if microphone is available."""
        try:
            with self.microphone as source:
                pass
            return True
        except Exception as e:
            logger.warning(f"Microphone not available: {e}")
            return False


class TextToSpeechService:
    """Text-to-speech service using pyttsx3 (offline)."""

    def __init__(self, voice_id: Optional[str] = None):
        """
        Initialize text-to-speech service.
        
        Args:
            voice_id: Optional voice ID to use. If None, uses first available voice.
        """
        try:
            self.engine = pyttsx3.init()
            self.engine.setProperty("rate", settings.tts_rate)
            
            # Set voice
            voices = self.engine.getProperty("voices")
            if voices:
                if voice_id:
                    # Try to find the specified voice
                    matching_voices = [v for v in voices if v.id == voice_id]
                    if matching_voices:
                        self.engine.setProperty("voice", voice_id)
                    else:
                        self.engine.setProperty("voice", voices[0].id)
                else:
                    self.engine.setProperty("voice", voices[0].id)
            
            logger.info(f"TextToSpeech service initialized (rate: {settings.tts_rate})")
        except Exception as e:
            logger.error(f"Failed to initialize TTS: {e}")
            self.engine = None

    @staticmethod
    def get_available_voices() -> List[Dict[str, Any]]:
        """
        Get list of available voices.
        
        Returns:
            List of voice dicts with id and name
        """
        try:
            engine = pyttsx3.init()
            voices = engine.getProperty("voices")
            
            voice_list = []
            for voice in voices:
                voice_list.append({
                    "id": voice.id,
                    "name": voice.name,
                    "gender": getattr(voice, "gender", "unknown"),
                    "languages": getattr(voice, "languages", [])
                })
            
            logger.info(f"Found {len(voice_list)} available voices")
            return voice_list
        except Exception as e:
            logger.warning(f"Error enumerating voices: {e}")
            return []

    def set_voice(self, voice_id: str) -> bool:
        """
        Switch to a different voice.
        
        Args:
            voice_id: ID of the voice to use
        
        Returns:
            bool: True if successful, False otherwise
        """
        if not self.engine:
            return False
        
        try:
            voices = self.engine.getProperty("voices")
            if any(v.id == voice_id for v in voices):
                self.engine.setProperty("voice", voice_id)
                logger.info(f"Switched to voice {voice_id}")
                return True
            else:
                logger.warning(f"Voice {voice_id} not found")
                return False
        except Exception as e:
            logger.error(f"Failed to set voice: {e}")
            return False

    async def speak(self, text: str) -> bool:
        """
        Speak text using text-to-speech.
        
        Args:
            text: Text to speak
        
        Returns:
            bool: True if successful, False otherwise
        """
        if not self.engine:
            logger.error("TTS engine not initialized")
            return False

        try:
            # Run in thread pool to avoid blocking
            await asyncio.to_thread(
                self._speak_sync,
                text
            )
            logger.debug(f"Spoke text: {text[:50]}...")
            return True
        except Exception as e:
            logger.error(f"TTS error: {e}")
            return False

    def _speak_sync(self, text: str) -> None:
        """Synchronous TTS operation."""
        try:
            self.engine.say(text)
            self.engine.runAndWait()
        except Exception as e:
            logger.error(f"TTS runAndWait error: {e}")
            raise

    def set_rate(self, rate: int) -> None:
        """Set speech rate (words per minute)."""
        if self.engine:
            self.engine.setProperty("rate", rate)
            logger.debug(f"TTS rate set to {rate}")

    def is_available(self) -> bool:
        """Check if TTS engine is available."""
        return self.engine is not None

    async def shutdown(self) -> None:
        """Shutdown TTS engine."""
        if self.engine:
            try:
                self.engine.stop()
            except:
                pass
        logger.info("TextToSpeech service shutdown")


class SpeechService:
    """
    Main Speech Service - Coordinates both STT and TTS.
    
    Handles:
    - Speech recognition from microphone
    - Text-to-speech output
    - Audio device enumeration and selection
    - Status callbacks
    """

    def __init__(self, mic_device_index: int = 0):
        """
        Initialize speech service.
        
        Args:
            mic_device_index: Index of microphone device to use
        """
        self.stt = SpeechToTextService(device_index=mic_device_index)
        self.tts = TextToSpeechService()
        
        # Callbacks
        self.on_listening: Optional[Callable] = None
        self.on_speech_recognized: Optional[Callable] = None
        self.on_speaking: Optional[Callable] = None
        
        logger.info("Speech service initialized")

    async def listen_and_recognize(
        self,
        timeout: int = 10,
        on_listening: Optional[Callable] = None
    ) -> Optional[str]:
        """
        Listen for speech and recognize it.
        
        Args:
            timeout: Seconds to wait for speech
            on_listening: Callback when listening starts
        
        Returns:
            str: Recognized text, or None
        """
        if not self.stt.is_available():
            logger.error("Microphone not available")
            return None

        # Emit listening event
        if on_listening:
            on_listening()
        elif self.on_listening:
            self.on_listening()

        text = await self.stt.recognize(timeout=timeout)

        if text:
            if self.on_speech_recognized:
                self.on_speech_recognized(text)

        return text

    async def speak(
        self,
        text: str,
        on_speaking: Optional[Callable] = None
    ) -> bool:
        """
        Speak text.
        
        Args:
            text: Text to speak
            on_speaking: Callback when speaking starts
        
        Returns:
            bool: True if successful
        """
        if not self.tts.is_available():
            logger.warning("TTS not available, skipping speech")
            return False

        if on_speaking:
            on_speaking()
        elif self.on_speaking:
            self.on_speaking()

        return await self.tts.speak(text)

    def is_available(self) -> bool:
        """Check if speech service is fully available."""
        return self.stt.is_available() and self.tts.is_available()

    def get_microphones(self) -> List[Dict[str, Any]]:
        """
        Get list of available microphone devices.
        
        Returns:
            List of microphone device info
        """
        return SpeechToTextService.get_available_microphones()

    def set_microphone(self, device_index: int) -> bool:
        """
        Switch to a different microphone device.
        
        Args:
            device_index: Index of the device to use
        
        Returns:
            bool: True if successful
        """
        return self.stt.set_device(device_index)

    def get_voices(self) -> List[Dict[str, Any]]:
        """
        Get list of available voices.
        
        Returns:
            List of voice device info
        """
        return TextToSpeechService.get_available_voices()

    def set_voice(self, voice_id: str) -> bool:
        """
        Switch to a different voice.
        
        Args:
            voice_id: ID of the voice to use
        
        Returns:
            bool: True if successful
        """
        return self.tts.set_voice(voice_id)

    async def shutdown(self) -> None:
        """Shutdown speech service."""
        await self.tts.shutdown()
        logger.info("Speech service shutdown")
