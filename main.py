"""
Zeno - A Jarvis-like AI Desktop Assistant
Entry point for the application.

Usage:
    python main.py                  # Interactive mode
    python main.py --web            # Web UI mode
    python main.py --web --port 8001  # Web UI on custom port
"""

import sys
import asyncio
import argparse
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from config import settings
from utils.logger import setup_logging, get_logger
from core.assistant import Assistant
from database import DatabaseManager
from services.llm_service import LLMService
from services.speech_service import SpeechService
from services.task_service import TaskService
from services.settings_service import SettingsService
from services.integration_service import IntegrationService
from services.notification_service import NotificationService
from ui.web_app import create_app

logger = None


def initialize_app() -> tuple:
    """Initialize application components."""
    global logger
    
    # Setup logging first
    setup_logging()
    logger = get_logger(__name__)
    
    logger.info("=" * 60)
    logger.info(f"Starting {settings.app_name} v{settings.app_version}")
    logger.info("=" * 60)
    
    # Validate configuration
    try:
        settings.validate()
        logger.info("Configuration validated")
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        sys.exit(1)
    
    # Initialize database
    db_manager = DatabaseManager()
    db_manager.init_db()
    logger.info("Database initialized")
    
    # Initialize settings service
    settings_service = SettingsService(db_manager)
    logger.info("Settings service initialized")
    
    # Initialize notification service
    notification_service = NotificationService()
    logger.info("Notification service initialized")
    
    # Initialize integration service
    integration_service = IntegrationService(notification_service)
    logger.info("Integration service initialized")
    
    # Initialize assistant
    assistant = Assistant(db_manager)
    logger.info("Assistant initialized")
    
    # Initialize LLM Service
    try:
        llm_service = LLMService()
        assistant.llm_service = llm_service
        logger.info(f"LLM service initialized: {settings.llm_provider}")
    except Exception as e:
        logger.warning(f"LLM service initialization failed: {e}")
        assistant.llm_service = None
    
    # Initialize Speech Service
    try:
        mic_device = settings_service.get("mic_device_index", 0)
        speech_service = SpeechService(mic_device_index=mic_device)
        assistant.speech_service = speech_service
        if speech_service.is_available():
            logger.info("Speech service initialized")
        else:
            logger.warning("Speech service not fully available")
    except Exception as e:
        logger.warning(f"Speech service initialization failed: {e}")
        assistant.speech_service = None
    
    # Initialize Task Service
    try:
        task_service = TaskService(db_manager)
        assistant.task_service = task_service
        logger.info("Task service initialized")
    except Exception as e:
        logger.warning(f"Task service initialization failed: {e}")
        assistant.task_service = None
    
    # Set Integration Service
    assistant.integration_service = integration_service
    
    return assistant, db_manager, settings_service, notification_service, integration_service


async def initialize_services(assistant: Assistant) -> None:
    """Async initialization of services."""
    # Initialize LLM health check
    if assistant.llm_service:
        try:
            is_healthy = await assistant.llm_service.initialize()
            if is_healthy:
                logger.info("LLM service health check: OK")
            else:
                logger.warning("LLM service health check failed")
                assistant.llm_service = None
        except Exception as e:
            logger.error(f"LLM health check failed: {e}")
            assistant.llm_service = None
    
    # Initialize Task service scheduler
    if assistant.task_service:
        try:
            await assistant.task_service.initialize()
            logger.info("Task service scheduler started")
        except Exception as e:
            logger.error(f"Task service initialization failed: {e}")


async def run_interactive_mode(assistant: Assistant) -> None:
    """Run in interactive mode for testing."""
    logger.info("Running in interactive mode")
    logger.info("Commands: 'exit' to quit, 'voice' for voice input, 'task' to create task, 'history' to see messages")
    
    # Start a session
    session_id = assistant.start_session("Interactive Session")
    logger.info(f"Session started: {session_id}")
    
    while True:
        try:
            user_input = input("\nYou: ").strip()
            
            if user_input.lower() == "exit":
                logger.info("Exiting...")
                break
            elif user_input.lower() == "voice":
                if not assistant.speech_service:
                    print("Speech service not available")
                    continue
                print("Listening...")
                response = await assistant.listen_and_respond()
                if response:
                    print(f"\nAssistant: {response}")
                continue
            elif user_input.lower() == "task":
                task_text = input("Task description: ").strip()
                if assistant.task_service and task_text:
                    task_id = await assistant.task_service.create_task_from_text(task_text)
                    if task_id:
                        print(f"Task created: #{task_id}")
                continue
            elif user_input.lower() == "history":
                print(f"\nMemory: {assistant.get_memory_summary()}")
                continue
            elif not user_input:
                continue
            
            # Process user input
            response = await assistant.process_user_input(user_input)
            print(f"\nAssistant: {response}")
            
        except KeyboardInterrupt:
            logger.info("\nInterrupted by user")
            break
        except Exception as e:
            logger.error(f"Error in interactive mode: {e}")
            continue


async def main_async(assistant: Assistant) -> None:
    """Async entry point."""
    # Initialize async services
    await initialize_services(assistant)
    
    # Run interactive mode
    await run_interactive_mode(assistant)


def start_web_server(
    assistant: Assistant,
    db_manager: DatabaseManager,
    llm_service: LLMService,
    task_service: TaskService,
    speech_service: SpeechService,
    settings_service: SettingsService,
    notification_service: NotificationService,
    integration_service: IntegrationService,
    port: int = 8000,
) -> None:
    """Start the web UI server."""
    try:
        import uvicorn
        
        logger.info("=" * 60)
        logger.info(f"Starting Web UI Server on http://localhost:{port}")
        logger.info("=" * 60)
        
        # Create the FastAPI app with initialized services
        app = create_app(
            db=db_manager,
            assistant=assistant,
            llm_service=llm_service,
            task_service=task_service,
            speech_service=speech_service,
            settings_service=settings_service,
            integration_service=integration_service,
        )
        
        # Run the server
        uvicorn.run(
            app,
            host="0.0.0.0",
            port=port,
            log_level="info",
        )
    except ImportError:
        logger.error("uvicorn not installed. Install with: pip install uvicorn")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Failed to start web server: {e}")
        sys.exit(1)


def main():
    """Main entry point."""
    # Parse command-line arguments
    parser = argparse.ArgumentParser(
        description="ZENO AI Assistant",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                  # Interactive mode
  python main.py --web            # Web UI mode
  python main.py --web --port 8001  # Custom port
        """,
    )
    parser.add_argument("--web", action="store_true", help="Start web UI mode")
    parser.add_argument("--port", type=int, default=8000, help="Web server port (default: 8000)")
    args = parser.parse_args()
    
    try:
        # Initialize all components
        assistant, db_manager, settings_service, notification_service, integration_service = initialize_app()
        
        if args.web:
            # Web UI mode - requires async init first
            asyncio.run(initialize_services(assistant))
            start_web_server(
                assistant=assistant,
                db_manager=db_manager,
                llm_service=assistant.llm_service,
                task_service=assistant.task_service,
                speech_service=assistant.speech_service,
                settings_service=settings_service,
                notification_service=notification_service,
                integration_service=integration_service,
                port=args.port,
            )
        else:
            # Interactive mode (default)
            asyncio.run(main_async(assistant))
        
    except Exception as e:
        if logger:
            logger.critical(f"Critical error: {e}")
        else:
            print(f"Critical error: {e}")
        sys.exit(1)
    finally:
        if 'assistant' in locals():
            # Sync shutdown of async services
            if assistant.task_service:
                asyncio.run(assistant.task_service.shutdown())
            if assistant.speech_service:
                asyncio.run(assistant.speech_service.shutdown())
            assistant.shutdown()


if __name__ == "__main__":
    main()

