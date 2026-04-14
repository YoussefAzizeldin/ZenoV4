# Zeno Architecture Documentation

## Overview

Zeno is built with **clean architecture** principles, separating concerns into distinct layers that communicate through well-defined interfaces.

```
┌─────────────────────────────────────────────────────────────┐
│                    UI Layer (Phase 8)                        │
│              (PyQt6 - Sleek Desktop Interface)               │
└────────────┬────────────────────────────────────────────────┘
             │ UI Events / Callbacks
             ↓
┌─────────────────────────────────────────────────────────────┐
│              Core Assistant (Brain)                          │
│  ┌─────────────────────────────────────────────────────────┐│
│  │  Assistant Orchestrator: Coordinates all interactions   ││
│  ├─────────────────────────────────────────────────────────┤│
│  │  Memory: Manages conversation context                  ││
│  │  ResponseProcessor: Parses & formats LLM responses    ││
│  └─────────────────────────────────────────────────────────┘│
└────────────┬────────────────────────────────────────────────┘
             │ Service Calls
             ↓
┌─────────────────────────────────────────────────────────────┐
│              Services Layer (Pluggable)                      │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │  LLM Service │  │ Speech       │  │ Task Service │     │
│  │ (OpenAI,    │  │ Recognition  │  │ (Reminders,  │     │
│  │  Claude,    │  │ & Synthesis  │  │  Tasks)      │     │
│  │  Local)     │  │              │  │              │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Integration Service (Phase 7)                       │  │
│  │  Google Calendar | Gmail | Discord | WhatsApp       │  │
│  └──────────────────────────────────────────────────────┘  │
└────────────┬────────────────────────────────────────────────┘
             │ Queries & Writes
             ↓
┌─────────────────────────────────────────────────────────────┐
│              Database Layer (SQLAlchemy)                     │
│  ┌───────────────────────────────────────────────────────┐ │
│  │  Conversation Messages | Sessions                    │ │
│  │  Tasks & Reminders | Settings                        │ │
│  │  User Preferences | Conversation History             │ │
│  └───────────────────────────────────────────────────────┘ │
│                   SQLite Backend                            │
└─────────────────────────────────────────────────────────────┘

        ┌──────────────────────────────────────┐
        │  Configuration & Logging (Base)       │
        │  .env → Settings → Logger             │
        └──────────────────────────────────────┘
```

## Module Breakdown

### 1. Config Layer (`config/`)

**Responsibility**: Centralized configuration management

- `settings.py`: Loads all environment variables from `.env` with sensible defaults
  - Properties for every configurable value
  - Validation method to check critical settings
  - No hardcoded values anywhere in codebase

- `constants.py`: Application-wide constants
  - Message limits, timeouts, feature flags
  - Theme/UI constants
  - Integration placeholders

**Key Pattern**: Single source of truth. Services import `settings` and read from it.

### 2. Utils Layer (`utils/`)

**Responsibility**: Shared infrastructure and helpers

- `logger.py`: Unified logging setup
  - All modules use `get_logger(__name__)` for consistent formatting
  - Both console and file logging
  - Suppresses verbose logs from external libraries

- `decorators.py`: Reusable decorators
  - `@retry()`: Exponential backoff for flaky operations
  - `@timing()`: Execution time logging
  - `@safe_call()`: Error handling wrapper

- `helpers.py`: Common utilities
  - Text sanitization, token estimation
  - JSON parsing, priority parsing
  - General-purpose functions

### 3. Database Layer (`database/`)

**Responsibility**: Data persistence and retrieval

**Models** (`models.py`):
```
ConversationMessage → Individual message records
ConversationSession → Session groupings with metadata
Task → User tasks/todos with priority & status
Reminder → Scheduled notifications
Setting → Key-value store for preferences
AssistantState → Current assistant status
```

**Manager** (`db_manager.py`):
- Context manager for safe database access
- CRUD operations for all models
- Automatic connection pooling
- Foreign key support for SQLite

**Key Pattern**: Context manager ensures commits and rollbacks are handled safely.
Usage: `with db_manager.get_db_session() as session: ...`

### 4. Core Layer (`core/`)

**Responsibility**: Assistant logic and orchestration (no external service code)

`assistant.py` - **Main Orchestrator**:
- Central dispatch point for all operations
- Manages session lifecycle
- Routes to services (speech, LLM, tasks)
- Handles response processing
- Emits status/thinking callbacks to UI

`memory.py` - **Conversation Memory**:
- Maintains in-memory message history
- Tracks token usage
- Provides context window for LLM
- Auto-trims to MAX_CONVERSATION_HISTORY

`response_processor.py` - **Response Formatting**:
- Parses LLM responses (plain text + JSON)
- Extracts action intents
- Formats for UI display
- Validates response structure

**Key Pattern**: Pure Python, no GUI dependencies. Services are injected.

### 5. Services Layer (`services/`)

**Responsibility**: External integrations and specialized functions

**Architecture**: Each service follows the same pattern:
```python
class Service:
    async def initialize(self):
        """Setup (API keys, resources)"""
    
    async def operation(self, params):
        """Perform service-specific work"""
    
    async def shutdown(self):
        """Cleanup resources"""
```

**Planned Services**:
- `llm_service.py`: LLM provider abstraction (Phase 2)
- `speech_service.py`: Speech-to-text + TTS (Phase 3)
- `task_service.py`: Task scheduling with APScheduler (Phase 4)
- `notification_service.py`: OS-level notifications
- `integration_service.py`: Calendar, Discord, WhatsApp (Phase 7)

**Key Pattern**: Services are optional. Assistant gracefully degrades if a service is unavailable.

### 6. UI Layer (`ui/`)

**Responsibility**: User-facing interface (you're handling this)

**Planned Components**:
- `main_window.py`: Main application window
- `chat_widget.py`: Chat display & input
- `task_widget.py`: Task/reminder panel
- `settings_widget.py`: Preferences UI

**Connection Point**: UI creates Assistant instance, registers callbacks:
```python
assistant.on_response = ui.display_response
assistant.on_thinking = ui.show_thinking
assistant.on_status_change = ui.update_status
```

## Data Flow Example: User Message

### User types "Remind me to call mom at 5pm"

```
1. UI.on_message_sent("Remind me to call mom at 5pm")
   ↓
2. Assistant.process_user_input(message)
   ├─ Validate & sanitize input
   ├─ Add to Memory
   ├─ Send to LLM Service with context
   │   └─ LLM returns: "I'll set a reminder for 5pm to call your mom"
   ├─ ResponseProcessor detects action intent: "set_reminder"
   ├─ Handle action → Task Service creates reminder
   ├─ Store in Database
   └─ Return response to UI
   ↓
3. UI.display_response("I'll set a reminder...")
4. UI.show_notification("Reminder set for 5pm")
```

## Key Design Decisions

### 1. **Async/Await Ready**
All long-running operations (LLM calls, speech processing) designed to be non-blocking.

### 2. **Service Injection**
Services are injected into Assistant, not imported. Allows:
- MIA services (graceful degradation)
- Easy testing with mocks
- Runtime service swapping

### 3. **Callback System**
UI communicates back via callbacks, not polling:
```python
assistant.on_response = lambda msg: print(msg)
assistant.on_thinking = lambda msg: print(f"🤔 {msg}")
assistant.on_status_change = lambda status: ui.update_status(status)
```

### 4. **Database-First Architecture**
Everything goes to the database:
- Both user and assistant messages
- All tasks and reminders
- User settings and preferences
- Conversation sessions

This enables:
- Future ML/learning (long-term memory)
- Analytics
- Audit trails
- Multi-device sync (Phase 8)

### 5. **Configuration Over Code**
`.env` file drives behavior. No code changes needed for:
- Switching LLM providers
- Adjusting voice settings
- Customizing model parameters
- Enabling/disabling features

## Dependency Graph

```
main.py
├── config (settings, constants)
├── utils (logging, helpers)
├── database (db_manager)
│   └── database.models
├── core (assistant)
│   ├── core.memory
│   ├── core.response_processor
│   └── database
└── services (LLM, speech, tasks — pluggable)
    └── database
```

**Key Property**: No circular dependencies. Clear flow:
- UI → Core → Services → Database
- No backlinks to higher layers

## Extensibility Points

### Add a New Service

1. Create `services/your_service.py`
```python
class YourService:
    async def initialize(self): ...
    async def main_operation(self): ...
```

2. Inject into Assistant:
```python
assistant.your_service = YourService()
```

3. Call from core:
```python
result = await self.your_service.main_operation()
```

### Add a New Model

1. Define in `database/models.py`
2. Operations in `database/db_manager.py`
3. Use in services

### Swap LLM Provider

Just change `.env`:
```
LLM_PROVIDER=anthropic
```

Service handles the rest.

## Testing Strategy

Unit tests will focus on:
- Memory management
- Response processing
- Database operations
- Configuration loading

Integration tests will verify:
- Assistant orchestration
- Service communication
- End-to-end workflows

## Performance Considerations

- **Message Processing**: <1s for response generation (LLM latency)
- **Speech Recognition**: Non-blocking, processed in background
- **Database**: Indexed queries on timestamp and status
- **Memory**: Capped at MAX_CONVERSATION_HISTORY for bounded memory usage

## Security Notes

- No API keys hardcoded (always from `.env`)
- SQL injection prevented (SQLAlchemy ORM)
- User input sanitized before processing
- Messages stored locally, not sent to external systems unnecessarily

## Future Enhancements (Roadmap)

**Phase 2+**: LLM integration  
**Phase 3+**: Voice I/O  
**Phase 4+**: Task management  
**Phase 5+**: Long-term memory & learning  
**Phase 6+**: Multi-agent support  
**Phase 7+**: Calendar/email/Discord integration  
**Phase 8+**: Polished UI  
**Phase 9**: Mobile companion app  
**Phase 10**: Cloud sync & multi-device support  

## Files to Read First

1. `config/settings.py` — Understand configuration
2. `core/assistant.py` — Understand main orchestration
3. `database/models.py` — Understand data structure
4. `main.py` — Understand startup flow

---

**Created**: Phase 1  
**Status**: Architecture complete, ready for service integration
