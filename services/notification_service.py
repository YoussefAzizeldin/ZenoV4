"""
Notification Service - Handles system and integration notifications.

Provides desktop notifications and in-app notification management.
"""
import asyncio
from typing import Optional, Callable, Dict, Any
from datetime import datetime

from utils.logger import get_logger

logger = get_logger(__name__)


class NotificationService:
    """Service for managing notifications across the system."""

    def __init__(self):
        """Initialize notification service."""
        self.notifications: list = []
        self.on_notification: Optional[Callable] = None
        self.desktop_supported = self._check_desktop_support()
        logger.info(f"Notification service initialized (desktop support: {self.desktop_supported})")

    def _check_desktop_support(self) -> bool:
        """Check if desktop notifications are supported."""
        try:
            import plyer
            return True
        except ImportError:
            logger.warning("plyer not installed, desktop notifications disabled")
            return False

    async def show_notification(
        self,
        title: str,
        message: str,
        notification_type: str = "info",
        show_desktop: bool = True
    ) -> None:
        """
        Show a notification.
        
        Args:
            title: Notification title
            message: Notification message
            notification_type: Type (info, success, warning, error)
            show_desktop: Whether to show desktop notification
        """
        notification = {
            "id": str(datetime.now().timestamp()),
            "title": title,
            "message": message,
            "type": notification_type,
            "timestamp": datetime.now().isoformat(),
            "read": False
        }

        self.notifications.append(notification)
        
        # Keep only last 50 notifications
        if len(self.notifications) > 50:
            self.notifications.pop(0)

        logger.info(f"Notification: {title} - {message}")

        # Emit to UI
        if self.on_notification:
            await self.on_notification(notification)

        # Show desktop notification if supported and enabled
        if show_desktop and self.desktop_supported:
            try:
                import plyer
                plyer.notification.notify(
                    title=title,
                    message=message,
                    app_name="Zeno AI",
                    timeout=5
                )
            except Exception as e:
                logger.warning(f"Desktop notification failed: {e}")

    async def notify_integration_event(
        self,
        integration: str,
        event: str,
        details: str = "",
        show_desktop: bool = True
    ) -> None:
        """
        Notify about integration events.
        
        Args:
            integration: Integration name (whatsapp, discord)
            event: Event type (connected, disconnected, message, error)
            details: Additional details
            show_desktop: Whether to show desktop notification
        """
        title_map = {
            "connected": f"{integration.title()} Connected",
            "disconnected": f"{integration.title()} Disconnected",
            "message": f"New {integration.title()} Message",
            "error": f"{integration.title()} Error",
            "mention": f"{integration.title()} Mention",
        }

        title = title_map.get(event, f"{integration.title()} {event.title()}")
        message = details or f"{integration.title()} {event}"

        await self.show_notification(
            title=title,
            message=message,
            notification_type="info" if event in ["connected", "message"] else "warning",
            show_desktop=show_desktop
        )

    async def notify_system_event(
        self,
        event: str,
        details: str = "",
        show_desktop: bool = False
    ) -> None:
        """
        Notify about system events.
        
        Args:
            event: System event (startup, error, etc.)
            details: Additional details
            show_desktop: Whether to show desktop notification
        """
        title = f"System {event.title()}"
        message = details or f"System event: {event}"

        await self.show_notification(
            title=title,
            message=message,
            notification_type="info",
            show_desktop=show_desktop
        )

    def get_notifications(self, unread_only: bool = False, limit: int = 20) -> list:
        """
        Get notifications.
        
        Args:
            unread_only: Only return unread notifications
            limit: Maximum number to return
            
        Returns:
            List of notifications
        """
        notifications = self.notifications
        if unread_only:
            notifications = [n for n in notifications if not n["read"]]
        
        return notifications[-limit:]

    def mark_as_read(self, notification_id: str) -> bool:
        """
        Mark a notification as read.
        
        Args:
            notification_id: Notification ID
            
        Returns:
            bool: True if found and marked
        """
        for notification in self.notifications:
            if notification["id"] == notification_id:
                notification["read"] = True
                return True
        return False

    def clear_notifications(self) -> None:
        """Clear all notifications."""
        self.notifications.clear()
        logger.info("All notifications cleared")

    def get_unread_count(self) -> int:
        """Get count of unread notifications."""
        return sum(1 for n in self.notifications if not n["read"])