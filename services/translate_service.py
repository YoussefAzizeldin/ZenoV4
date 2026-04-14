"""
Translation Service - Handles text translation.

Features:
- Multi-language translation
- Language detection
- Integration with Claude API for high-quality translation
"""
from typing import Dict, Any, Optional
from datetime import datetime
from utils.logger import get_logger

logger = get_logger(__name__)


class TranslationService:
    """Handles text translation between languages."""

    # Common language codes
    LANGUAGES = {
        "english": "en",
        "spanish": "es",
        "french": "fr",
        "german": "de",
        "italian": "it",
        "portuguese": "pt",
        "russian": "ru",
        "japanese": "ja",
        "chinese": "zh",
        "korean": "ko",
        "arabic": "ar",
        "hindi": "hi",
    }

    LANGUAGE_NAMES = {v: k for k, v in LANGUAGES.items()}

    @staticmethod
    async def detect_language(text: str) -> str:
        """
        Detect the language of text.
        
        Args:
            text: Text to detect language from
            
        Returns:
            Language code (e.g., 'en', 'fr', etc.)
        """
        try:
            # In production, would use langdetect or similar library
            # For now, simple heuristic-based detection
            logger.debug(f"Detecting language for: {text[:50]}")
            
            # Check for common words/patterns
            text_lower = text.lower()
            
            # Simple heuristics
            if any(word in text_lower for word in ["hola", "buenos", "gracias", "por favor"]):
                return "es"  # Spanish
            elif any(word in text_lower for word in ["bonjour", "merci", "s'il vous plaît"]):
                return "fr"  # French
            elif any(word in text_lower for word in ["danke", "bitte", "hallo"]):
                return "de"  # German
            elif any(word in text_lower for word in ["ciao", "grazie", "per favore"]):
                return "it"  # Italian
            else:
                return "en"  # Default to English
        except Exception as e:
            logger.error(f"Language detection error: {e}")
            return "en"

    @staticmethod
    async def translate(
        text: str,
        target_language: str,
        source_language: Optional[str] = None,
        llm_service=None
    ) -> Dict[str, Any]:
        """
        Translate text to target language.
        
        Args:
            text: Text to translate
            target_language: Target language name or code
            source_language: Source language (auto-detected if None)
            llm_service: LLM service for high-quality translation
            
        Returns:
            Dictionary with translation result
        """
        try:
            logger.info(f"Translation request: {text[:50]} -> {target_language}")
            
            # Normalize language names
            if len(target_language) > 2:
                target_lang_code = TranslationService.LANGUAGES.get(
                    target_language.lower(), "en"
                )
            else:
                target_lang_code = target_language.lower()
            
            # Auto-detect source if not provided
            if not source_language:
                source_lang_code = await TranslationService.detect_language(text)
                source_language = TranslationService.LANGUAGE_NAMES.get(
                    source_lang_code, "English"
                )
            else:
                if len(source_language) > 2:
                    source_lang_code = TranslationService.LANGUAGES.get(
                        source_language.lower(), "en"
                    )
                else:
                    source_lang_code = source_language.lower()
            
            # Use Claude for translation if available
            if llm_service:
                logger.debug("Using LLM for translation")
                translation = await TranslationService._translate_with_llm(
                    text, target_language, source_language, llm_service
                )
            else:
                # Fallback mock translation
                logger.debug("Using mock translation")
                translation = await TranslationService._translate_mock(
                    text, target_lang_code
                )
            
            return {
                "status": "success",
                "original_text": text,
                "translated_text": translation,
                "source_language": source_language,
                "target_language": target_language,
                "timestamp": datetime.now().isoformat(),
            }
        except Exception as e:
            logger.error(f"Translation error: {e}")
            return {
                "status": "error",
                "error": str(e)
            }

    @staticmethod
    async def _translate_with_llm(
        text: str,
        target_language: str,
        source_language: str,
        llm_service
    ) -> str:
        """Use Claude API for translation."""
        try:
            prompt = f"Translate the following {source_language} text to {target_language}. Only provide the translation, no explanation.\n\nText: {text}"
            
            # Call LLM via assistant
            response = await llm_service.generate_response(
                context=[],
                user_message=prompt,
                timeout=15
            )
            
            return response.strip()
        except Exception as e:
            logger.error(f"LLM translation failed: {e}")
            # Fallback to mock
            return await TranslationService._translate_mock(text, target_language)

    @staticmethod
    async def _translate_mock(text: str, target_lang_code: str) -> str:
        """Mock translation for demonstration."""
        # Simple mock translation
        translations = {
            "es": f"[Spanish] {text}",
            "fr": f"[Français] {text}",
            "de": f"[Deutsch] {text}",
            "it": f"[Italiano] {text}",
            "pt": f"[Português] {text}",
            "ru": f"[Русский] {text}",
            "ja": f"[日本語] {text}",
            "zh": f"[中文] {text}",
            "ko": f"[한국어] {text}",
            "ar": f"[العربية] {text}",
        }
        
        return translations.get(target_lang_code, f"[{target_lang_code}] {text}")

    @staticmethod
    def format_translation_for_display(result: Dict[str, Any]) -> str:
        """Format translation result for chat display."""
        if result.get("status") != "success":
            return f"❌ Translation failed: {result.get('error', 'Unknown error')}"
        
        lines = [
            "🌐 **TRANSLATION RESULT**",
            "=" * 50,
            f"\n**Source Language:** {result.get('source_language')}",
            f"\n**Original Text:**",
            f"```\n{result.get('original_text')}\n```",
            f"\n**Target Language:** {result.get('target_language')}",
            f"\n**Translated Text:**",
            f"```\n{result.get('translated_text')}\n```",
            "\n" + "=" * 50,
        ]
        
        return "\n".join(lines)
