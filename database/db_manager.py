"""Database management and initialization."""
import json
from contextlib import contextmanager
from datetime import datetime
from typing import Optional, List

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session

from database.models import Base
from config import settings
from utils.logger import get_logger

logger = get_logger(__name__)


class DatabaseManager:
    """Handles all database operations and connection pooling."""

    def __init__(self, database_url: Optional[str] = None):
        """Initialize database connection."""
        self.database_url = database_url or settings.database_url
        self.engine = None
        self.SessionLocal = None
        self._init_connection()

    def _init_connection(self):
        """Initialize SQLAlchemy engine and session factory."""
        self.engine = create_engine(
            self.database_url,
            echo=settings.database_echo,
            connect_args={"check_same_thread": False}  # For SQLite
            if "sqlite" in self.database_url
            else {},
        )

        # Enable foreign keys for SQLite
        if "sqlite" in self.database_url:
            @event.listens_for(self.engine, "connect")
            def set_sqlite_pragma(dbapi_conn, connection_record):
                cursor = dbapi_conn.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

        self.SessionLocal = sessionmaker(
            autocommit=False, autoflush=False, bind=self.engine
        )
        logger.info(f"Database initialized: {self.database_url}")

    def init_db(self):
        """Create all tables."""
        try:
            Base.metadata.create_all(bind=self.engine)
            logger.info("Database tables created successfully")
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            raise

    @contextmanager
    def get_db_session(self) -> Session:
        """Context manager for database sessions."""
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            session.close()

    def close(self):
        """Close database connection."""
        if self.engine:
            self.engine.dispose()
            logger.info("Database connection closed")

    # === Conversation Methods ===

    def add_message(
        self, session_id: int, role: str, content: str, tokens_used: int = 0
    ) -> int:
        """Add a message to a conversation session."""
        from database.models import ConversationMessage

        with self.get_db_session() as session:
            message = ConversationMessage(
                role=role,
                content=content,
                tokens_used=tokens_used,
            )
            session.add(message)
            session.flush()  # Get the ID before commit
            message_id = message.id
            
        logger.debug(f"Message added: {message_id} ({role})")
        return message_id

    def get_conversation_history(
        self, session_id: int, limit: int = 50
    ) -> List[dict]:
        """Get conversation history for a session."""
        from database.models import ConversationMessage

        with self.get_db_session() as session:
            messages = (
                session.query(ConversationMessage)
                .order_by(ConversationMessage.timestamp.desc())
                .limit(limit)
                .all()
            )
            return [
                {
                    "id": msg.id,
                    "timestamp": msg.timestamp.isoformat(),
                    "role": msg.role,
                    "content": msg.content,
                    "tokens_used": msg.tokens_used,
                }
                for msg in reversed(messages)
            ]

    def create_session(self, title: str = "New Session") -> int:
        """Create a new conversation session."""
        from database.models import ConversationSession

        with self.get_db_session() as session:
            conv_session = ConversationSession(title=title)
            session.add(conv_session)
            session.flush()
            session_id = conv_session.id
            
        logger.info(f"Conversation session created: {session_id}")
        return session_id

    def get_sessions(self, limit: int = 20) -> List[dict]:
        """Get recent conversation sessions."""
        from database.models import ConversationSession

        with self.get_db_session() as session:
            sessions = (
                session.query(ConversationSession)
                .order_by(ConversationSession.last_message_at.desc())
                .limit(limit)
                .all()
            )
            return [
                {
                    "id": s.id,
                    "title": s.title,
                    "created_at": s.created_at.isoformat(),
                    "message_count": s.message_count,
                }
                for s in sessions
            ]

    # === Task Methods ===

    def create_task(
        self,
        title: str,
        description: str = None,
        due_date: datetime = None,
        priority: str = "normal",
        category: str = None,
    ) -> int:
        """Create a new task."""
        from database.models import Task

        with self.get_db_session() as session:
            task = Task(
                title=title,
                description=description,
                due_date=due_date,
                priority=priority,
                category=category,
            )
            session.add(task)
            session.flush()
            task_id = task.id
            
        logger.info(f"Task created: {task_id} - {title}")
        return task_id

    def get_tasks(self, status: str = "pending", limit: int = 20) -> List[dict]:
        """Get tasks by status."""
        from database.models import Task

        with self.get_db_session() as session:
            tasks = (
                session.query(Task)
                .filter(Task.status == status)
                .order_by(Task.due_date.asc())
                .limit(limit)
                .all()
            )
            return [
                {
                    "id": t.id,
                    "title": t.title,
                    "description": t.description,
                    "due_date": t.due_date.isoformat() if t.due_date else None,
                    "status": t.status,
                    "priority": t.priority,
                    "category": t.category,
                }
                for t in tasks
            ]

    def update_task_status(self, task_id: int, status: str) -> bool:
        """Update task status."""
        from database.models import Task

        with self.get_db_session() as session:
            task = session.query(Task).filter(Task.id == task_id).first()
            if task:
                task.status = status
                if status == "completed":
                    task.completed_at = datetime.utcnow()
                logger.debug(f"Task {task_id} status updated to {status}")
                return True
        return False

    # === Setting Methods ===

    def get_setting(self, key: str, default: str = None) -> Optional[str]:
        """Get a setting value."""
        from database.models import Setting

        with self.get_db_session() as session:
            setting = session.query(Setting).filter(Setting.key == key).first()
            return setting.value if setting else default

    def set_setting(self, key: str, value: str, data_type: str = "string"):
        """Set a setting value."""
        from database.models import Setting

        with self.get_db_session() as session:
            setting = session.query(Setting).filter(Setting.key == key).first()
            if setting:
                setting.value = value
            else:
                setting = Setting(key=key, value=value, data_type=data_type)
                session.add(setting)
            logger.debug(f"Setting updated: {key} = {value}")

    def get_all_settings(self) -> dict:
        """Get all settings as a dictionary."""
        from database.models import Setting

        with self.get_db_session() as session:
            settings_list = session.query(Setting).all()
            return {s.key: s.value for s in settings_list}
