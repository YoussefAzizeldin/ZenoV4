"""Database models using SQLAlchemy ORM."""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, Float
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class ConversationMessage(Base):
    """Stores individual messages in a conversation."""

    __tablename__ = "conversation_messages"

    id = Column(Integer, primary_key=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    role = Column(String(20), nullable=False)  # "user", "assistant", "system"
    content = Column(Text, nullable=False)
    tokens_used = Column(Integer, default=0)  # For tracking API usage
    extra_data = Column(Text, default=None)  # JSON string for extra data

    def __repr__(self):
        return f"<ConversationMessage(id={self.id}, role={self.role}, timestamp={self.timestamp})>"


class ConversationSession(Base):
    """Represents a conversation session with the assistant."""

    __tablename__ = "conversation_sessions"

    id = Column(Integer, primary_key=True)
    title = Column(String(255), nullable=False, default="Untitled")
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    last_message_at = Column(DateTime, default=datetime.utcnow)
    message_count = Column(Integer, default=0)
    is_archived = Column(Boolean, default=False)
    summary = Column(Text, default=None)  # Auto-generated session summary

    def __repr__(self):
        return f"<ConversationSession(id={self.id}, title={self.title}, messages={self.message_count})>"


class Task(Base):
    """Represents a task or reminder."""

    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, default=None)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    due_date = Column(DateTime, default=None, index=True)
    completed_at = Column(DateTime, default=None)
    status = Column(String(20), default="pending")  # pending, in_progress, completed, cancelled
    priority = Column(String(20), default="normal")  # low, normal, high, urgent
    category = Column(String(100), default=None)  # work, personal, health, etc.
    is_recurring = Column(Boolean, default=False)
    recurrence_pattern = Column(String(100), default=None)  # cron-like pattern for later

    def __repr__(self):
        return f"<Task(id={self.id}, title={self.title}, status={self.status})>"


class Reminder(Base):
    """Represents a reminder (can be tied to a task or standalone)."""

    __tablename__ = "reminders"

    id = Column(Integer, primary_key=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, default=None)
    scheduled_time = Column(DateTime, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    task_id = Column(Integer, default=None)  # Reference to task if applicable
    is_notified = Column(Boolean, default=False)
    notification_time = Column(DateTime, default=None)
    repeat_interval = Column(String(50), default=None)  # For recurring reminders

    def __repr__(self):
        return f"<Reminder(id={self.id}, title={self.title}, scheduled_time={self.scheduled_time})>"


class Setting(Base):
    """Key-value store for application settings and user preferences."""

    __tablename__ = "settings"

    id = Column(Integer, primary_key=True)
    key = Column(String(255), unique=True, nullable=False, index=True)
    value = Column(Text, nullable=False)
    data_type = Column(String(50), default="string")  # string, integer, boolean, json
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<Setting(key={self.key}, value={self.value})>"


class AssistantState(Base):
    """Tracks assistant internal state and preferences."""

    __tablename__ = "assistant_state"

    id = Column(Integer, primary_key=True)
    current_session_id = Column(Integer, default=None)
    is_listening = Column(Boolean, default=False)
    is_processing = Column(Boolean, default=False)
    last_activity = Column(DateTime, default=datetime.utcnow)
    voice_enabled = Column(Boolean, default=True)
    preferred_model = Column(String(100), default="gpt-4-turbo-preview")
    personality_tone = Column(String(50), default="professional")  # professional, casual, friendly, etc.

    def __repr__(self):
        return f"<AssistantState(current_session={self.current_session_id}, listening={self.is_listening})>"
