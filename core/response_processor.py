"""Response processing and formatting."""
import json
from typing import Dict, Any, Optional
from utils.logger import get_logger

logger = get_logger(__name__)


class ResponseProcessor:
    """Processes and formats assistant responses."""

    @staticmethod
    def process_llm_response(response: str) -> Dict[str, Any]:
        """
        Process raw LLM response into structured format.
        
        Handles:
        - Plain text responses
        - JSON-formatted responses
        - Action directives
        - Error cases
        """
        result = {
            "type": "text",
            "content": response,
            "actions": [],
            "error": None,
        }

        # Try to extract JSON actions if present
        try:
            # Check if response contains JSON action directive
            if "```json" in response:
                json_start = response.find("```json") + 7
                json_end = response.find("```", json_start)
                if json_end > json_start:
                    json_str = response[json_start:json_end].strip()
                    actions = json.loads(json_str)
                    result["actions"] = actions if isinstance(actions, list) else [actions]
                    # Extract just the text without JSON
                    text_before = response[:response.find("```json")].strip()
                    text_after = response[json_end + 3:].strip()
                    result["content"] = (text_before + " " + text_after).strip() or response
                    result["type"] = "text_with_actions"
            elif response.startswith("{") or response.startswith("["):
                # Try parsing entire response as JSON
                try:
                    parsed = json.loads(response)
                    if isinstance(parsed, dict) and "content" in parsed:
                        result["content"] = parsed.get("content", response)
                        result["actions"] = parsed.get("actions", [])
                        result["type"] = "structured"
                except json.JSONDecodeError:
                    pass
        except Exception as e:
            logger.debug(f"Could not extract actions from response: {e}")

        return result

    @staticmethod
    def format_for_display(response: str, max_length: Optional[int] = None) -> str:
        """Format response for UI display."""
        # Remove excessive whitespace
        formatted = "\n".join(line.rstrip() for line in response.split("\n"))

        if max_length and len(formatted) > max_length:
            formatted = formatted[:max_length] + "..."

        return formatted

    @staticmethod
    def extract_action_intent(response: str) -> Optional[str]:
        """
        Extract action intent from response.
        
        Examples:
        - "create_task", "set_reminder", "search_web", "send_email"
        - Returns None if no action intent detected
        """
        action_keywords = {
            "task": ["create task", "add task", "new task", "make task"],
            "reminder": ["remind", "set reminder", "set alarm", "wake"],
            "search": ["search", "find", "look up", "google"],
            "email": ["email", "send email", "message"],
            "calendar": ["calendar", "schedule", "book", "event"],
            "open": ["open", "launch", "start"],
        }

        response_lower = response.lower()
        for action, keywords in action_keywords.items():
            if any(keyword in response_lower for keyword in keywords):
                return action

        return None

    @staticmethod
    def parse_task_from_response(response: str) -> Optional[Dict[str, Any]]:
        """Extract task details from response if action is task-related."""
        # This is a simple version; will be enhanced in Phase 5
        task = {
            "title": None,
            "description": None,
            "priority": "normal",
            "due_date": None,
        }

        lines = response.split("\n")
        for line in lines:
            line_lower = line.lower()
            if "title:" in line_lower or "task:" in line_lower:
                task["title"] = line.split(":", 1)[1].strip()
            elif "description:" in line_lower or "details:" in line_lower:
                task["description"] = line.split(":", 1)[1].strip()
            elif "priority:" in line_lower:
                task["priority"] = line.split(":", 1)[1].strip().lower()
            elif "due:" in line_lower or "due_date:" in line_lower:
                task["due_date"] = line.split(":", 1)[1].strip()

        return task if task.get("title") else None
