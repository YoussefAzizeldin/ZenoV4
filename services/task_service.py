"""
Task Service - Manages tasks, reminders, and scheduling.

Features:
- Create and manage tasks
- Schedule reminders with APScheduler
- Parse natural language task descriptions
- Task notifications
"""
import asyncio
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Callable
from dateutil import parser as date_parser

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from database import DatabaseManager
from config import settings
from utils.logger import get_logger
from utils.helpers import parse_priority

logger = get_logger(__name__)


class TaskService:
    """
    Task and Reminder Service.
    
    Manages:
    - Task CRUD operations
    - Reminder scheduling
    - Natural language task parsing
    - Task notifications
    """

    def __init__(self, db_manager: DatabaseManager):
        """Initialize task service."""
        self.db = db_manager
        self.scheduler = AsyncIOScheduler()
        
        # Callbacks
        self.on_task_created: Optional[Callable] = None
        self.on_reminder_triggered: Optional[Callable] = None
        self.on_task_completed: Optional[Callable] = None
        
        logger.info("Task service initialized")

    async def initialize(self) -> None:
        """Start scheduler and load existing reminders."""
        try:
            if not self.scheduler.running:
                self.scheduler.start()
                logger.info("Task scheduler started")
                
                # Load existing reminders
                await self._load_pending_reminders()
        except Exception as e:
            logger.error(f"Failed to initialize task scheduler: {e}")
            raise

    async def _load_pending_reminders(self) -> None:
        """Load and reschedule pending reminders from database."""
        try:
            # Get reminders from database
            from database.models import Reminder
            from sqlalchemy import func
            
            with self.db.get_db_session() as session:
                reminders = session.query(Reminder).filter(
                    Reminder.is_notified == False,
                    Reminder.scheduled_time > datetime.utcnow()
                ).all()
                
                for reminder in reminders:
                    await self._schedule_reminder(reminder.id, reminder.scheduled_time)
                
                logger.info(f"Loaded {len(reminders)} pending reminders")
        except Exception as e:
            logger.error(f"Failed to load reminders: {e}")

    async def create_task_from_text(
        self,
        text: str,
        category: str = "general"
    ) -> Optional[int]:
        """
        Create task from natural language text.
        
        Examples:
        - "Buy milk tomorrow at 5pm"
        - "Call mom Monday morning, high priority"
        - "Review code, low priority, due Friday"
        
        Args:
            text: Natural language task description
            category: Task category
        
        Returns:
            int: Task ID if created, None otherwise
        """
        try:
            # Parse task details from text
            title, description, due_date, priority = self._parse_task_text(text)
            
            # Create task
            task_id = self.db.create_task(
                title=title,
                description=description,
                due_date=due_date,
                priority=priority,
                category=category
            )
            
            # Emit callback
            if self.on_task_created:
                self.on_task_created(task_id, title)
            
            logger.info(f"Task created: {task_id} - {title}")
            return task_id
            
        except Exception as e:
            logger.error(f"Failed to create task from text: {e}")
            return None

    def _parse_task_text(self, text: str) -> tuple:
        """
        Parse natural language task description.
        
        Returns:
            (title, description, due_date, priority)
        """
        import re
        
        # Default values
        title = text
        description = None
        due_date = None
        priority = "normal"
        
        try:
            # Extract priority
            priority = parse_priority(text)
            
            # Try to extract due date using common patterns
            due_date_candidates = [
                r"(?:due|by)\s+(\w+\s+\d+|tomorrow|today|monday|tuesday|wednesday|thursday|friday|saturday|sunday)",
                r"(monday|tuesday|wednesday|thursday|friday|saturday|sunday)",
                r"(\d{1,2}/\d{1,2})",
            ]
            
            for pattern in due_date_candidates:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    try:
                        due_date = date_parser.parse(match.group(1), fuzzy=True)
                        # Set to start of day if not specified
                        if due_date.hour == 0 and due_date.minute == 0:
                            due_date = due_date.replace(hour=9)  # Default 9am
                        break
                    except:
                        pass
            
            # Clean up title (remove priority and date info)
            title = re.sub(r"(?:high|low|urgent|important|priority)", "", text, flags=re.IGNORECASE).strip()
            title = re.sub(r"(?:due|by)\s+\w+", "", title, flags=re.IGNORECASE).strip()
            
            # Limit title length
            if len(title) > 200:
                description = title
                title = title[:50]
            
        except Exception as e:
            logger.debug(f"Error parsing task text: {e}")
            # Use text as-is on error
            pass
        
        return title, description, due_date, priority

    async def create_reminder(
        self,
        title: str,
        scheduled_time: datetime,
        description: str = None,
        task_id: int = None
    ) -> Optional[int]:
        """
        Create a reminder.
        
        Args:
            title: Reminder title
            scheduled_time: When to trigger reminder
            description: Optional description
            task_id: Associated task ID if any
        
        Returns:
            int: Reminder ID if created, None otherwise
        """
        try:
            # Create reminder in database
            from database.models import Reminder
            from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean
            
            with self.db.get_db_session() as session:
                reminder = Reminder(
                    title=title,
                    description=description,
                    scheduled_time=scheduled_time,
                    task_id=task_id
                )
                session.add(reminder)
                session.flush()
                reminder_id = reminder.id
            
            # Schedule in APScheduler
            await self._schedule_reminder(reminder_id, scheduled_time)
            
            logger.info(f"Reminder created: {reminder_id} - {title}")
            return reminder_id
            
        except Exception as e:
            logger.error(f"Failed to create reminder: {e}")
            return None

    async def _schedule_reminder(self, reminder_id: int, scheduled_time: datetime) -> None:
        """Schedule a reminder using APScheduler."""
        try:
            self.scheduler.add_job(
                self._trigger_reminder,
                trigger='date',
                run_date=scheduled_time,
                args=[reminder_id],
                id=f"reminder_{reminder_id}",
                replace_existing=True
            )
            logger.debug(f"Reminder scheduled: {reminder_id} for {scheduled_time}")
        except Exception as e:
            logger.error(f"Failed to schedule reminder: {e}")

    async def _trigger_reminder(self, reminder_id: int) -> None:
        """Trigger a reminder when scheduled time arrives."""
        try:
            from database.models import Reminder
            
            with self.db.get_db_session() as session:
                reminder = session.query(Reminder).filter(Reminder.id == reminder_id).first()
                
                if reminder:
                    logger.info(f"Reminder triggered: {reminder.title}")
                    
                    # Mark as notified
                    reminder.is_notified = True
                    reminder.notification_time = datetime.utcnow()
                    
                    # Emit callback
                    if self.on_reminder_triggered:
                        self.on_reminder_triggered(reminder.title, reminder.description)
                    
        except Exception as e:
            logger.error(f"Error triggering reminder: {e}")

    async def complete_task(self, task_id: int) -> bool:
        """
        Mark a task as completed.
        
        Args:
            task_id: Task ID to complete
        
        Returns:
            bool: True if successful
        """
        try:
            success = self.db.update_task_status(task_id, "completed")
            
            if success and self.on_task_completed:
                self.on_task_completed(task_id)
            
            logger.info(f"Task completed: {task_id}")
            return success
        except Exception as e:
            logger.error(f"Failed to complete task: {e}")
            return False

    async def get_pending_tasks(self) -> List[Dict]:
        """Get all pending tasks."""
        try:
            return self.db.get_tasks(status="pending")
        except Exception as e:
            logger.error(f"Failed to get pending tasks: {e}")
            return []

    async def get_pending_reminders(self) -> List[Dict]:
        """Get all pending reminders."""
        from database.models import Reminder
        from datetime import datetime
        
        try:
            with self.db.get_db_session() as session:
                reminders = session.query(Reminder).filter(
                    Reminder.is_notified == False
                ).order_by(Reminder.scheduled_time).all()
                
                return [
                    {
                        "id": r.id,
                        "title": r.title,
                        "scheduled_time": r.scheduled_time.isoformat(),
                        "description": r.description,
                    }
                    for r in reminders
                ]
        except Exception as e:
            logger.error(f"Failed to get reminders: {e}")
            return []

    async def create_reminder_from_text(
        self,
        text: str
    ) -> Optional[int]:
        """
        Create reminder from natural language.
        
        Examples:
        - "Remind me to call mom tomorrow at 5pm"
        - "Reminder: meeting at 2pm next Friday"
        
        Args:
            text: Natural language reminder description
        
        Returns:
            int: Reminder ID if created, None otherwise
        """
        try:
            title, scheduled_time = self._parse_reminder_text(text)
            
            if scheduled_time and title:
                return await self.create_reminder(title, scheduled_time)
            
            return None
        except Exception as e:
            logger.error(f"Failed to create reminder from text: {e}")
            return None

    def _parse_reminder_text(self, text: str) -> tuple:
        """
        Parse reminder from natural language.
        
        Returns:
            (title, scheduled_time) or (title, None) if time can't be parsed
        """
        import re
        
        title = text
        scheduled_time = None
        
        try:
            # Remove "remind" variants
            title = re.sub(r"(?:remind|reminder)?\s*(?:me\s+)?(?:to\s+)?", "", text, flags=re.IGNORECASE).strip()
            
            # Try to extract time/date
            time_patterns = [
                r"(?:at|around|by)\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm)?)",
                r"(\d{1,2}:\d{2}\s*(?:am|pm)?)",
                r"(?:in|after)\s+(\d+)\s+(?:hours?|minutes?)",
                r"(tomorrow|today|tonight|monday|tuesday|wednesday|thursday|friday|saturday|sunday)",
            ]
            
            for pattern in time_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    try:
                        time_str = match.group(1)
                        
                        # Handle relative times like "in 5 minutes"
                        if "in" in text.lower():
                            in_match = re.search(r"in\s+(\d+)\s+(hours?|minutes?)", text, re.IGNORECASE)
                            if in_match:
                                amount = int(in_match.group(1))
                                unit = in_match.group(2).lower()
                                
                                if "minute" in unit:
                                    scheduled_time = datetime.utcnow() + timedelta(minutes=amount)
                                elif "hour" in unit:
                                    scheduled_time = datetime.utcnow() + timedelta(hours=amount)
                        else:
                            scheduled_time = date_parser.parse(time_str, fuzzy=True)
                        
                        break
                    except:
                        pass
            
            # Clean up title
            title = re.sub(r"(?:at|around|by|in|after)\s+\w+", "", title, flags=re.IGNORECASE).strip()
            title = re.sub(r"\s+", " ", title).strip()
            
        except Exception as e:
            logger.debug(f"Error parsing reminder text: {e}")
        
        return title, scheduled_time

    async def shutdown(self) -> None:
        """Shutdown task service."""
        try:
            if self.scheduler.running:
                self.scheduler.shutdown()
                logger.info("Task scheduler shutdown")
        except Exception as e:
            logger.error(f"Error shutting down scheduler: {e}")
