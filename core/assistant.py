"""Main Assistant orchestrator - the brain of Zeno."""
import asyncio
from datetime import datetime
from typing import Dict, Optional, Callable, Any

from core.memory import Memory
from core.response_processor import ResponseProcessor
from database import DatabaseManager
from services.region_service import RegionService
from services.integration_service import IntegrationService
from config import settings
from utils.logger import get_logger
from config.constants import MESSAGE_PROCESS_TIMEOUT

logger = get_logger(__name__)


class Assistant:
    """
    Main orchestrator for the Zeno AI Assistant.
    
    Coordinates:
    - LLM interactions
    - Memory management
    - Task/reminder system
    - Speech input/output
    - External integrations
    
    Designed to be UI-agnostic and pluggable.
    """

    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        """Initialize the Assistant."""
        self.memory = Memory()
        self.db_manager = db_manager or DatabaseManager()
        self.response_processor = ResponseProcessor()
        self.region_service = RegionService(default_region=settings.get("region", "UAE"))
        self.integration_service = None  # Will be set by main.py
        self.settings_service = None  # Will be set by main.py
        
        # Assistant state
        self.current_session_id: Optional[int] = None
        self.is_processing = False
        self.is_listening = False
        
        # Will be initialized in Phase 2, 3, etc.
        self.llm_service = None
        self.speech_service = None
        self.task_service = None
        
        # Callbacks for UI integration
        self.on_response: Optional[Callable] = None
        self.on_status_change: Optional[Callable] = None
        self.on_thinking: Optional[Callable] = None
        self.on_listening: Optional[Callable] = None
        self.on_speaking: Optional[Callable] = None
        
        logger.info("Assistant initialized")

    def start_session(self, title: str = "New Session") -> int:
        """Start a new conversation session."""
        self.current_session_id = self.db_manager.create_session(title)
        self.memory.set_current_session(self.current_session_id)
        logger.info(f"Session started: {self.current_session_id}")
        return self.current_session_id

    def load_session(self, session_id: int) -> bool:
        """Load a previous conversation session."""
        history = self.db_manager.get_conversation_history(session_id)
        if history:
            self.memory.set_current_session(session_id)
            for msg in history:
                self.memory.add_message(msg["role"], msg["content"], msg["tokens_used"])
            self.current_session_id = session_id
            logger.info(f"Session loaded: {session_id}")
            return True
        return False

    def switch_session(self, session_id: int) -> bool:
        """Switch to a different conversation session."""
        if self.db_manager.get_conversation_history(session_id) is not None:
            self.memory.set_current_session(session_id)
            self.current_session_id = session_id
            logger.info(f"Switched to session: {session_id}")
            return True
        return False

    async def process_user_input(self, user_message: str) -> str:
        """
        Process user input and generate assistant response.
        
        This is the main interaction loop:
        1. Validate input
        2. Add to memory
        3. Call LLM service
        4. Process response
        5. Handle any actions
        6. Store in database
        7. Return response to UI
        """
        if self.is_processing:
            logger.warning("Assistant already processing a message")
            return "I'm still thinking about your previous message..."

        self.is_processing = True
        self._emit_status("processing")

        try:
            # Validate and clean input
            if not user_message or not user_message.strip():
                return "Please enter a message."

            user_message = user_message.strip()
            logger.debug(f"Processing user message: {user_message[:80]}")
            
            # Add user message to memory
            self.memory.add_message("user", user_message)
            logger.debug("User message added to memory")
            
            self.db_manager.add_message(self.current_session_id, "user", user_message)
            logger.debug("User message added to database")

            # Get region context if relevant
            region_context = ""
            if self.region_service.is_location_sensitive(user_message):
                region_context = self.region_service.get_region_context(user_message)
                logger.debug(f"Added region context: {region_context[:100]}...")

            # Call LLM service (Phase 2)
            self._emit_thinking("Generating response...")
            
            if self.llm_service is None:
                # Fallback response for Phase 1
                logger.info("Using fallback response (LLM service not available)")
                assistant_response = await self._generate_fallback_response(user_message)
            else:
                try:
                    logger.debug("Calling LLM service")
                    # Include region context in the user message if available
                    enhanced_message = user_message
                    if region_context:
                        enhanced_message = f"{region_context}\n\nUser query: {user_message}"
                    
                    assistant_response = await self.llm_service.generate_response(
                        context=self.memory.get_context(),
                        user_message=enhanced_message,
                        timeout=MESSAGE_PROCESS_TIMEOUT,
                    )
                    logger.debug(f"LLM returned: {len(assistant_response)} chars")
                except Exception as e:
                    logger.error(f"LLM service failed: {e}")
                    assistant_response = f"I encountered an error generating a response: {str(e)}"

            # Process response
            processed = self.response_processor.process_llm_response(assistant_response)
            logger.debug(f"Response processed: {len(processed.get('content', ''))} chars, {len(processed.get('actions', []))} actions")
            
            # Add to memory (ONLY ONCE)
            self.memory.add_message("assistant", assistant_response)
            logger.debug("Assistant response added to memory")
            
            self.db_manager.add_message(
                self.current_session_id,
                "assistant",
                assistant_response,
            )
            logger.debug("Assistant response added to database")

            # Handle any detected actions
            if processed["actions"]:
                logger.info(f"Detected {len(processed['actions'])} actions in response")
                await self._handle_actions(processed["actions"])

            logger.info(f"Response generated: {len(assistant_response)} chars")
            return assistant_response

        except Exception as e:
            logger.error(f"Error processing message: {e}", exc_info=True)
            error_response = f"I encountered an error: {str(e)}"
            self.memory.add_message("assistant", error_response)
            return error_response

        finally:
            self.is_processing = False
            self._emit_status("idle")

    async def _generate_fallback_response(self, user_message: str) -> str:
        """Fallback response for Phase 1 (before LLM is integrated)."""
        # Simple responses for testing
        if "hello" in user_message.lower() or "hi" in user_message.lower():
            return "Hello! I'm Zeno, your AI assistant. I'm still waking up, but I'll be fully operational soon. What can I help you with?"
        elif "task" in user_message.lower() or "remind" in user_message.lower():
            return "I can help you create tasks and reminders once my task system is fully integrated. For now, tell me what you'd like to remember!"
        elif "who are you" in user_message.lower():
            return "I'm Zeno, your personal AI assistant. My goal is to help you stay organized, productive, and informed."
        else:
            return f"Thanks for your message: '{user_message}'. I'm learning to respond more intelligently soon!"

    async def _handle_actions(self, actions: list) -> None:
        """Process any actions detected in the response."""
        for action in actions:
            action_type = action.get("type", "").lower()
            
            if action_type == "create_task" and self.task_service:
                await self.task_service.create_task(
                    title=action.get("title"),
                    description=action.get("description"),
                    priority=action.get("priority", "normal"),
                )
            elif action_type == "set_reminder" and self.task_service:
                await self.task_service.set_reminder(
                    title=action.get("title"),
                    scheduled_time=action.get("time"),
                )
            elif action_type == "search" and self.llm_service:
                logger.info(f"Search action detected: {action.get('query')}")
                # Will be implemented in Phase 7

    def _emit_status(self, status: str) -> None:
        """Emit status change to UI."""
        if self.on_status_change:
            self.on_status_change(status)

    def _emit_thinking(self, message: str) -> None:
        """Emit thinking/processing message to UI."""
        if self.on_thinking:
            self.on_thinking(message)

    def get_memory_summary(self) -> str:
        """Get summary of current conversation memory."""
        return self.memory.get_summary()

    def get_sessions(self, limit: int = 20) -> list:
        """Get list of previous sessions."""
        return self.db_manager.get_sessions(limit)

    def get_current_tasks(self) -> list:
        """Get pending tasks."""
        return self.db_manager.get_tasks(status="pending")

    def shutdown(self) -> None:
        """Gracefully shutdown the assistant."""
        logger.info("Shutting down assistant...")
        self.db_manager.close()
        logger.info("Assistant shutdown complete")

    async def listen_and_respond(self) -> Optional[str]:
        """
        Listen for voice input and generate voice response.
        
        Returns:
            str: Assistant response, or None if failed
        """
        if not self.speech_service:
            logger.warning("Speech service not available")
            return None

        try:
            # Listen for user speech
            self._emit_status("listening")
            user_input = await self.speech_service.listen_and_recognize(
                on_listening=lambda: self._emit_listening(True)
            )

            if not user_input:
                logger.warning("No speech detected")
                self._emit_status("idle")
                return None

            # Process the input normally
            response = await self.process_user_input(user_input)

            # Speak the response
            if response:
                self._emit_speaking(True)
                await self.speech_service.speak(response)
                self._emit_speaking(False)

            return response

        except Exception as e:
            logger.error(f"Voice interaction error: {e}")
            self._emit_status("idle")
            return None

    def _emit_listening(self, is_listening: bool) -> None:
        """Emit listening state change."""
        self.is_listening = is_listening
        if self.on_listening:
            self.on_listening(is_listening)

    def _emit_speaking(self, is_speaking: bool) -> None:
        """Emit speaking state change."""
        if self.on_speaking:
            self.on_speaking(is_speaking)

    def __repr__(self):
        return f"<Assistant(session={self.current_session_id}, processing={self.is_processing})>"
