"""General helper functions."""
import re
import json
from datetime import datetime
from typing import Any, Dict, Optional


def sanitize_input(text: str, max_length: int = 5000) -> str:
    """Sanitize and clean user input."""
    if not isinstance(text, str):
        return ""
    
    # Remove excessive whitespace
    text = " ".join(text.split())
    
    # Truncate if too long
    if len(text) > max_length:
        text = text[:max_length] + "..."
    
    return text.strip()


def extract_json_from_text(text: str) -> Optional[Dict]:
    """Extract JSON object from text if present."""
    try:
        # Try to parse directly first
        return json.loads(text)
    except json.JSONDecodeError:
        # Try to find JSON in the text
        match = re.search(r'\{.*\}', text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                return None
    return None


def format_timestamp(dt: Optional[datetime] = None) -> str:
    """Format datetime to readable string."""
    if dt is None:
        dt = datetime.utcnow()
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate text to max length with suffix."""
    if len(text) <= max_length:
        return text
    return text[: max_length - len(suffix)] + suffix


def estimate_tokens(text: str, avg_chars_per_token: float = 4.0) -> int:
    """Rough estimate of tokens in text (for GPT models)."""
    return max(1, int(len(text) / avg_chars_per_token))


def parse_priority(priority_text: str) -> str:
    """Parse priority from natural language."""
    priority_text = priority_text.lower()
    
    if any(word in priority_text for word in ["urgent", "asap", "critical", "emergency"]):
        return "urgent"
    elif any(word in priority_text for word in ["high", "important", "significant"]):
        return "high"
    elif any(word in priority_text for word in ["low", "minor", "trivial"]):
        return "low"
    else:
        return "normal"


def safe_json_loads(text: str, default: Any = None) -> Any:
    """Safely load JSON with fallback."""
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return default


def safe_json_dumps(obj: Any, default: str = "{}") -> str:
    """Safely dump to JSON with fallback."""
    try:
        return json.dumps(obj)
    except TypeError:
        return default
