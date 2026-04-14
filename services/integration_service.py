"""
Integration Service - Manages external integrations (WhatsApp, Discord).

Provides framework for connecting to external services and handling events.
"""
import asyncio
from typing import Optional, Callable, Dict, Any
from datetime import datetime

from services.notification_service import NotificationService
from utils.logger import get_logger

logger = get_logger(__name__)


class IntegrationService:
    """Service for managing external integrations."""

    def __init__(self, notification_service: Optional[NotificationService] = None):
        """Initialize integration service."""
        self.notification_service = notification_service
        self.integrations: Dict[str, Dict[str, Any]] = {
            "whatsapp": {
                "enabled": False,
                "status": "disconnected",
                "config": {},
                "handler": None
            },
            "discord": {
                "enabled": False,
                "status": "disconnected", 
                "config": {},
                "handler": None
            }
        }
        self.on_message: Optional[Callable] = None
        logger.info("Integration service initialized")

    def configure_integration(
        self,
        integration: str,
        enabled: bool,
        config: Dict[str, Any] = None
    ) -> None:
        """
        Configure an integration.
        
        Args:
            integration: Integration name (whatsapp, discord)
            enabled: Whether to enable the integration
            config: Configuration dictionary
        """
        if integration not in self.integrations:
            logger.warning(f"Unknown integration: {integration}")
            return

        self.integrations[integration]["enabled"] = enabled
        if config:
            self.integrations[integration]["config"].update(config)

        logger.info(f"Integration {integration} configured: enabled={enabled}")

    async def start_integration(self, integration: str) -> bool:
        """
        Start an integration.
        
        Args:
            integration: Integration name
            
        Returns:
            bool: True if started successfully
        """
        if integration not in self.integrations:
            logger.warning(f"Unknown integration: {integration}")
            return False

        if not self.integrations[integration]["enabled"]:
            logger.info(f"Integration {integration} not enabled")
            return False

        try:
            # Update status
            self.integrations[integration]["status"] = "connecting"
            
            # Here would be the actual integration startup code
            # For now, just simulate connection
            await asyncio.sleep(1)  # Simulate connection time
            
            self.integrations[integration]["status"] = "connected"
            
            if self.notification_service:
                await self.notification_service.notify_integration_event(
                    integration, "connected", "Integration established"
                )
            
            logger.info(f"Integration {integration} started successfully")
            return True
            
        except Exception as e:
            self.integrations[integration]["status"] = "error"
            logger.error(f"Failed to start integration {integration}: {e}")
            
            if self.notification_service:
                await self.notification_service.notify_integration_event(
                    integration, "error", str(e)
                )
            return False

    async def stop_integration(self, integration: str) -> None:
        """
        Stop an integration.
        
        Args:
            integration: Integration name
        """
        if integration not in self.integrations:
            return

        try:
            # Here would be actual shutdown code
            self.integrations[integration]["status"] = "disconnected"
            
            if self.notification_service:
                await self.notification_service.notify_integration_event(
                    integration, "disconnected", "Integration stopped"
                )
            
            logger.info(f"Integration {integration} stopped")
            
        except Exception as e:
            logger.error(f"Error stopping integration {integration}: {e}")

    def get_integration_status(self, integration: str) -> Dict[str, Any]:
        """
        Get status of an integration.
        
        Args:
            integration: Integration name
            
        Returns:
            Status dictionary
        """
        if integration not in self.integrations:
            return {"status": "unknown"}
        
        return {
            "enabled": self.integrations[integration]["enabled"],
            "status": self.integrations[integration]["status"],
            "config": {k: "***" if "token" in k.lower() or "key" in k.lower() else v 
                      for k, v in self.integrations[integration]["config"].items()}
        }

    async def send_message(
        self,
        integration: str,
        target: str,
        message: str
    ) -> bool:
        """
        Send a message through an integration.
        
        Args:
            integration: Integration name
            target: Target (channel, user, etc.)
            message: Message to send
            
        Returns:
            bool: True if sent successfully
        """
        if integration not in self.integrations:
            logger.warning(f"Unknown integration: {integration}")
            return False

        if self.integrations[integration]["status"] != "connected":
            logger.warning(f"Integration {integration} not connected")
            return False

        try:
            # Here would be actual send logic
            logger.info(f"Would send message to {integration}/{target}: {message[:50]}...")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send message via {integration}: {e}")
            return False

    async def handle_incoming_message(
        self,
        integration: str,
        source: str,
        message: str,
        metadata: Dict[str, Any] = None
    ) -> None:
        """
        Handle incoming message from integration.
        
        Args:
            integration: Integration name
            source: Message source
            message: Message content
            metadata: Additional metadata
        """
        logger.info(f"Incoming {integration} message from {source}: {message[:50]}...")

        # Notify about new message
        if self.notification_service:
            await self.notification_service.notify_integration_event(
                integration, "message", f"From {source}: {message[:100]}..."
            )

        # Emit to assistant if callback set
        if self.on_message:
            await self.on_message(integration, source, message, metadata or {})

    def get_available_integrations(self) -> list:
        """Get list of available integrations."""
        return list(self.integrations.keys())

    async def shutdown(self) -> None:
        """Shutdown all integrations."""
        for integration in self.integrations:
            await self.stop_integration(integration)
        logger.info("Integration service shutdown")