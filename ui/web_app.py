"""
ZENO Web UI Application
FastAPI server providing REST API for the web interface
"""

import asyncio
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from core import Assistant
from services import LLMService, TaskService, SpeechService
from services.settings_service import SettingsService
from database import DatabaseManager
from utils.logger import get_logger

logger = get_logger(__name__)

# ─── Request/Response Models ───

class MessageRequest(BaseModel):
    message: str
    session_id: str = "web-ui-session"
    conversation_history: Optional[List[Dict[str, str]]] = None


class MessageResponse(BaseModel):
    response: str
    input_tokens: int = 0
    output_tokens: int = 0
    model: str = "claude-opus-4-1"
    timestamp: str


class TaskRequest(BaseModel):
    title: str
    description: Optional[str] = None
    due_date: Optional[str] = None
    priority: Optional[str] = "normal"


class TaskResponse(BaseModel):
    task_id: int
    title: str
    status: str
    created_at: str


class ReminderRequest(BaseModel):
    title: str
    scheduled_time: str


class ReminderResponse(BaseModel):
    reminder_id: int
    title: str
    scheduled_time: str


class StatusResponse(BaseModel):
    status: str
    uptime_seconds: int
    total_messages: int
    total_tasks: int
    total_reminders: int
    llm_provider: str


class SessionRequest(BaseModel):
    title: str = "New Chat"


class SessionResponse(BaseModel):
    session_id: int
    title: str
    created_at: str


class SessionsListResponse(BaseModel):
    sessions: List[Dict[str, Any]]


class SettingsResponse(BaseModel):
    settings: Dict[str, Any]


class SettingUpdateRequest(BaseModel):
    key: str
    value: Any


class IntegrationConfigRequest(BaseModel):
    integration: str
    enabled: bool
    config: Optional[Dict[str, Any]] = None


class IntegrationMessageRequest(BaseModel):
    integration: str
    target: str
    message: str


class IntegrationStatusResponse(BaseModel):
    integration: str
    enabled: bool
    status: str
    config: Dict[str, Any]


# ─── FastAPI App Setup ───

def create_app(
    db: DatabaseManager,
    assistant: Assistant,
    llm_service: LLMService,
    task_service: TaskService,
    speech_service: SpeechService,
    settings_service: SettingsService,
    integration_service,
    notification_service,
) -> FastAPI:
    """Create and configure FastAPI application"""

    app = FastAPI(
        title="ZENO AI v4.0",
        description="Web UI for ZENO AI Assistant",
        version="4.0.0",
    )

    # ─── CORS Middleware ───
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Store references
    app.db = db
    app.assistant = assistant
    app.llm_service = llm_service
    app.task_service = task_service
    app.speech_service = speech_service
    app.settings_service = settings_service
    app.integration_service = integration_service
    app.notification_service = notification_service
    app.start_time = datetime.now()

    # Initialize conversation session for web UI
    @app.on_event("startup")
    async def startup_event():
        """Initialize assistant session on app startup."""
        try:
            session_id = app.assistant.start_session("Web UI Session")
            logger.info(f"Web UI session initialized: {session_id}")
        except Exception as e:
            logger.error(f"Failed to initialize web session: {e}")

    # ─── Routes ───

    @app.get("/")
    async def root():
        """Serve main UI"""
        template_path = Path(__file__).parent / "templates" / "index.html"
        return FileResponse(template_path, media_type="text/html")

    @app.post("/api/message")
    async def send_message(req: MessageRequest) -> MessageResponse:
        """
        Send a message to Claude AI and get response
        
        Args:
            req: Message request with user input and conversation history
            
        Returns:
            MessageResponse with AI response and token usage
        """
        import uuid
        
        # Generate unique message ID for tracing
        msg_id = str(uuid.uuid4())[:8]
        
        try:
            logger.info(f"[MSG-{msg_id}] API request received: {req.message[:80]}")

            # Process message through assistant
            logger.debug(f"[MSG-{msg_id}] Processing through assistant")
            response = await app.assistant.process_user_input(req.message)
            logger.debug(f"[MSG-{msg_id}] Got response from assistant: {len(response)} chars")

            # Get token counts from LLM service
            input_tokens = len(req.message.split())  # Rough estimate
            output_tokens = len(response.split())  # Rough estimate

            result = MessageResponse(
                response=response or "I encountered an issue processing your request.",
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                timestamp=datetime.now().isoformat(),
            )
            
            logger.info(f"[MSG-{msg_id}] Response ready: {output_tokens} output tokens")
            return result

        except Exception as e:
            logger.error(f"[MSG-{msg_id}] Error processing message: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))

    @app.post("/api/task")
    async def create_task(req: TaskRequest) -> TaskResponse:
        """
        Create a new task from request
        
        Args:
            req: Task creation request
            
        Returns:
            TaskResponse with created task info
        """
        try:
            logger.info(f"Task creation: {req.title}")

            task_text = req.title
            if req.description:
                task_text += f" - {req.description}"
            if req.due_date:
                task_text += f" by {req.due_date}"

            task_id = await app.task_service.create_task_from_text(task_text)

            return TaskResponse(
                task_id=task_id,
                title=req.title,
                status="pending",
                created_at=datetime.now().isoformat(),
            )

        except Exception as e:
            logger.error(f"Error creating task: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    @app.post("/api/reminder")
    async def create_reminder(req: ReminderRequest) -> ReminderResponse:
        """
        Create a reminder
        
        Args:
            req: Reminder creation request
            
        Returns:
            ReminderResponse with reminder info
        """
        try:
            logger.info(f"Reminder creation: {req.title} at {req.scheduled_time}")

            reminder_text = f"{req.title} at {req.scheduled_time}"
            reminder_id = await app.task_service.create_reminder_from_text(reminder_text)

            return ReminderResponse(
                reminder_id=reminder_id,
                title=req.title,
                scheduled_time=req.scheduled_time,
            )

        except Exception as e:
            logger.error(f"Error creating reminder: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    @app.get("/api/status")
    async def get_status() -> StatusResponse:
        """
        Get system status
        
        Returns:
            StatusResponse with current system metrics
        """
        try:
            uptime = (datetime.now() - app.start_time).total_seconds()
            
            # Get stats from assistant
            session = app.db.get_session()
            try:
                from database.models import ConversationMessage
                msg_count = session.query(ConversationMessage).count()
            finally:
                session.close()

            return StatusResponse(
                status="online",
                uptime_seconds=int(uptime),
                total_messages=msg_count,
                total_tasks=0,
                total_reminders=0,
                llm_provider="claude-opus-4-1",
            )

        except Exception as e:
            logger.error(f"Error getting status: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    @app.get("/api/health")
    async def health_check():
        """Health check endpoint"""
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "services": {
                "llm": "online",
                "database": "online",
                "task_service": "online",
            }
        }

    # ─── Audio Device Routes ───

    @app.get("/api/audio/microphones")
    async def get_microphones():
        """
        Get list of available microphone devices
        
        Returns:
            List of microphone devices with index and name
        """
        try:
            if not app.speech_service:
                raise Exception("Speech service not available")
            
            microphones = app.speech_service.get_microphones()
            return {"microphones": microphones}
        except Exception as e:
            logger.error(f"Error getting microphones: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    @app.post("/api/audio/microphone")
    async def set_microphone(device_index: int):
        """
        Switch to a different microphone device
        
        Args:
            device_index: Index of the microphone device
        """
        try:
            if not app.speech_service:
                raise Exception("Speech service not available")
            
            success = app.speech_service.set_microphone(device_index)
            if success:
                # Also update settings
                app.settings_service.set("mic_device_index", device_index)
                return {"status": "success", "device_index": device_index}
            else:
                raise HTTPException(status_code=400, detail="Failed to set microphone device")
        except Exception as e:
            logger.error(f"Error setting microphone: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    # ─── Voice Routes ───

    @app.get("/api/audio/voices")
    async def get_voices():
        """
        Get list of available voices for TTS
        
        Returns:
            List of voice info dicts
        """
        try:
            if not app.speech_service:
                raise Exception("Speech service not available")
            
            voices = app.speech_service.get_voices()
            return {"voices": voices}
        except Exception as e:
            logger.error(f"Error getting voices: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    @app.post("/api/audio/voice")
    async def set_voice(voice_id: str):
        """
        Switch to a different voice
        
        Args:
            voice_id: ID of the voice to use
        """
        try:
            if not app.speech_service:
                raise Exception("Speech service not available")
            
            success = app.speech_service.set_voice(voice_id)
            if success:
                # Also update settings
                app.settings_service.set("tts_voice_id", voice_id)
                return {"status": "success", "voice_id": voice_id}
            else:
                raise HTTPException(status_code=400, detail="Failed to set voice")
        except Exception as e:
            logger.error(f"Error setting voice: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    @app.post("/api/audio/speak")
    async def speak_text(text: str):
        """
        Speak text using TTS
        
        Args:
            text: Text to speak
        """
        try:
            if not app.speech_service:
                raise Exception("Speech service not available")
            
            success = await app.speech_service.speak(text)
            if success:
                return {"status": "success", "text_length": len(text)}
            else:
                raise HTTPException(status_code=400, detail="Failed to speak text")
        except Exception as e:
            logger.error(f"Error speaking text: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    @app.post("/api/sessions")
    async def create_session(req: SessionRequest) -> SessionResponse:
        """
        Create a new chat session
        
        Args:
            req: Session creation request
            
        Returns:
            SessionResponse with new session info
        """
        try:
            session_id = app.assistant.start_session(req.title)
            session_info = app.db.get_sessions(limit=1)[0]  # Get the newly created session
            return SessionResponse(
                session_id=session_info["id"],
                title=session_info["title"],
                created_at=session_info["created_at"],
            )
        except Exception as e:
            logger.error(f"Error creating session: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    @app.get("/api/sessions")
    async def list_sessions() -> SessionsListResponse:
        """
        Get list of all chat sessions
        
        Returns:
            SessionsListResponse with all sessions
        """
        try:
            sessions = app.db.get_sessions(limit=50)
            return SessionsListResponse(sessions=sessions)
        except Exception as e:
            logger.error(f"Error listing sessions: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    @app.post("/api/sessions/{session_id}/switch")
    async def switch_session(session_id: int):
        """
        Switch to a different chat session
        
        Args:
            session_id: ID of session to switch to
        """
        try:
            success = app.assistant.switch_session(session_id)
            if not success:
                raise HTTPException(status_code=404, detail="Session not found")
            return {"status": "switched", "session_id": session_id}
        except Exception as e:
            logger.error(f"Error switching session: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    @app.get("/api/sessions/{session_id}/history")
    async def get_session_history(session_id: int):
        """
        Get message history for a specific session
        
        Args:
            session_id: ID of session
            
        Returns:
            List of messages
        """
        try:
            history = app.db.get_conversation_history(session_id)
            return {"session_id": session_id, "messages": history}
        except Exception as e:
            logger.error(f"Error getting session history: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    @app.get("/api/settings")
    async def get_settings() -> SettingsResponse:
        """
        Get all application settings
        
        Returns:
            SettingsResponse with all settings
        """
        try:
            settings = app.settings_service.get_all()
            return SettingsResponse(settings=settings)
        except Exception as e:
            logger.error(f"Error getting settings: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    @app.post("/api/settings")
    async def update_setting(req: SettingUpdateRequest):
        """
        Update a single setting
        
        Args:
            req: Setting update request
        """
        try:
            app.settings_service.set(req.key, req.value)
            return {"status": "updated", "key": req.key, "value": req.value}
        except Exception as e:
            logger.error(f"Error updating setting {req.key}: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    # ─── Integration Routes ───

    @app.get("/api/integrations")
    async def get_integrations():
        """
        Get list of available integrations
        
        Returns:
            List of integration names
        """
        try:
            integrations = app.integration_service.get_available_integrations()
            return {"integrations": integrations}
        except Exception as e:
            logger.error(f"Error getting integrations: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    @app.get("/api/integrations/{integration}")
    async def get_integration_status(integration: str) -> IntegrationStatusResponse:
        """
        Get status of a specific integration
        
        Args:
            integration: Integration name (whatsapp, discord)
            
        Returns:
            Integration status
        """
        try:
            status = app.integration_service.get_integration_status(integration)
            return IntegrationStatusResponse(
                integration=integration,
                enabled=status["enabled"],
                status=status["status"],
                config=status["config"]
            )
        except Exception as e:
            logger.error(f"Error getting integration status for {integration}: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    @app.post("/api/integrations/{integration}/config")
    async def configure_integration(integration: str, req: IntegrationConfigRequest):
        """
        Configure an integration
        
        Args:
            integration: Integration name
            req: Configuration request
        """
        try:
            app.integration_service.configure_integration(
                integration, req.enabled, req.config
            )
            return {"status": "configured", "integration": integration}
        except Exception as e:
            logger.error(f"Error configuring integration {integration}: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    @app.post("/api/integrations/{integration}/start")
    async def start_integration(integration: str):
        """
        Start an integration
        
        Args:
            integration: Integration name
        """
        try:
            success = await app.integration_service.start_integration(integration)
            if success:
                return {"status": "started", "integration": integration}
            else:
                raise HTTPException(status_code=400, detail=f"Failed to start {integration}")
        except Exception as e:
            logger.error(f"Error starting integration {integration}: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    @app.post("/api/integrations/{integration}/stop")
    async def stop_integration(integration: str):
        """
        Stop an integration
        
        Args:
            integration: Integration name
        """
        try:
            await app.integration_service.stop_integration(integration)
            return {"status": "stopped", "integration": integration}
        except Exception as e:
            logger.error(f"Error stopping integration {integration}: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    @app.post("/api/integrations/{integration}/send")
    async def send_integration_message(integration: str, req: IntegrationMessageRequest):
        """
        Send a message through an integration
        
        Args:
            integration: Integration name
            req: Message request
        """
        try:
            success = await app.integration_service.send_message(
                integration, req.target, req.message
            )
            if success:
                return {"status": "sent", "integration": integration, "target": req.target}
            else:
                raise HTTPException(status_code=400, detail=f"Failed to send message via {integration}")
        except Exception as e:
            logger.error(f"Error sending message via {integration}: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    return app
