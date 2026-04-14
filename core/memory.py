"""Assistant memory management for conversation context."""
from datetime import datetime
from typing import List, Dict, Optional
from dataclasses import dataclass, field

from config.constants import MAX_CONVERSATION_HISTORY, CONTEXT_WINDOW
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class Message:
    """Represents a single message in conversation."""

    role: str  # "user", "assistant", "system"
    content: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    tokens: int = 0

    def to_dict(self) -> Dict:
        """Convert to dictionary for API calls."""
        return {
            "role": self.role,
            "content": self.content,
        }


class Memory:
    """Manages conversation memory and context for multiple sessions."""

    def __init__(self, max_history: int = MAX_CONVERSATION_HISTORY):
        """Initialize memory."""
        self.sessions: Dict[int, List[Message]] = {}  # session_id -> messages
        self.current_session_id: Optional[int] = None
        self.max_history = max_history
        logger.debug("Memory initialized")

    def set_current_session(self, session_id: int) -> None:
        """Set the current active session."""
        self.current_session_id = session_id
        if session_id not in self.sessions:
            self.sessions[session_id] = []
        logger.debug(f"Switched to session {session_id}")

    def add_message(self, role: str, content: str, tokens: int = 0) -> None:
        """Add a message to the current session."""
        if self.current_session_id is None:
            logger.warning("No current session set, cannot add message")
            return

        message = Message(role=role, content=content, tokens=tokens)
        if self.current_session_id not in self.sessions:
            self.sessions[self.current_session_id] = []
        self.sessions[self.current_session_id].append(message)

        # Trim history if too long
        if len(self.sessions[self.current_session_id]) > self.max_history:
            removed = self.sessions[self.current_session_id].pop(0)
            logger.debug(f"Message history trimmed for session {self.current_session_id}, {len(self.sessions[self.current_session_id])} messages retained")

    def get_context(self, num_messages: int = CONTEXT_WINDOW) -> List[Dict]:
        """Get recent messages for context in LLM calls from current session."""
        if self.current_session_id is None or self.current_session_id not in self.sessions:
            return []

        messages = self.sessions[self.current_session_id]
        start_idx = max(0, len(messages) - num_messages)
        return [msg.to_dict() for msg in messages[start_idx:]]

    def get_session_history(self, session_id: int) -> List[Dict]:
        """Get complete message history for a specific session."""
        if session_id not in self.sessions:
            return []
        return [msg.to_dict() for msg in self.sessions[session_id]]

    def clear_session(self, session_id: int) -> None:
        """Clear all messages from a specific session."""
        if session_id in self.sessions:
            self.sessions[session_id].clear()
            logger.info(f"Session {session_id} memory cleared")

    def clear(self) -> None:
        """Clear all messages from all sessions."""
        self.sessions.clear()
        self.current_session_id = None
        logger.info("All memory cleared")

    def get_summary(self) -> str:
        """Get a text summary of all sessions."""
        if not self.sessions:
            return "No messages yet."

        summary_parts = [f"Total sessions: {len(self.sessions)}"]
        total_messages = sum(len(msgs) for msgs in self.sessions.values())
        summary_parts.append(f"Total messages: {total_messages}")

        # Get sample of most recent messages across all sessions
        all_recent = []
        for session_id, messages in self.sessions.items():
            if messages:
                recent = messages[-1]  # Most recent per session
                all_recent.append((session_id, recent))

        if all_recent:
            summary_parts.append("Recent messages by session:")
            for session_id, msg in sorted(all_recent, key=lambda x: x[1].timestamp, reverse=True)[:5]:
                role_str = msg.role.upper()
                content_preview = msg.content[:50] + "..." if len(msg.content) > 50 else msg.content
                summary_parts.append(f"  Session {session_id} - {role_str}: {content_preview}")

        return "\n".join(summary_parts)

    def __repr__(self):
        total_msgs = sum(len(msgs) for msgs in self.sessions.values())
        return f"<Memory(sessions={len(self.sessions)}, messages={total_msgs})>"
