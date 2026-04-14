# Zeno - AI Desktop Assistant

A Jarvis-inspired AI assistant framework built with clean architecture, modular services, and database-backed memory.

## Overview

Zeno is an extensible AI assistant foundation built for future LLM, speech, task, and UI integrations. This README now contains the complete project summary, architecture, setup, capabilities, and phase roadmap.

## Quick Start

### Prerequisites

- Python 3.10 or higher
- `pip`
- `.env` file created from `.env.example`

### Setup

1. Open the project root:
   ```bash
   cd d:\Creation\ZenoV4
   ```

2. Create and activate the virtual environment:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Copy the sample environment file:
   ```bash
   copy .env.example .env
   ```

5. Run the application:
   ```bash
   python main.py
   ```

## Run Modes

### CLI Mode

```bash
python main.py
```

### Web UI Mode

```bash
python main.py --web
```

The web UI runs a FastAPI server and serves the browser interface at `http://localhost:8000`.

## Project Structure

```
ZenoV4/
├── config/              # Environment and settings management
├── core/                # Assistant orchestration and response processing
├── services/            # Pluggable integrations (LLM, speech, tasks, notifications)
├── database/            # SQLAlchemy models and persistence
├── ui/                  # Interface integration point and web UI support
├── utils/               # Shared utilities and logging
├── tests/               # Test suite
├── main.py              # Entry point
├── requirements.txt     # Python dependencies
├── .env.example         # Config template
└── README.md            # This file
```

## Architecture

Zeno follows a layered architecture so each component can evolve independently.

### Layers

- **UI Layer**
  - Handles user interaction in CLI or browser.
  - Uses callbacks to communicate with the core.
- **Core Layer**
  - Orchestrates assistant workflows and session state.
  - Maintains conversation memory and response formatting.
- **Services Layer**
  - Implements external capabilities for LLM, speech, tasks, and notifications.
  - Can be swapped or disabled without changing core behavior.
- **Database Layer**
  - Persists sessions, messages, tasks, reminders, settings, and assistant state.
  - Uses SQLAlchemy for safe data management.

### Architecture Diagram

```
User Interface
       ↓
Core Assistant
       ↓
Services Layer
       ↓
Database Layer
```

### Design Principles

- **Separation of concerns**: UI, core, services, and database are decoupled.
- **Pluggable services**: Easy provider swapping and extension.
- **Database-first**: Interaction history is stored for analytics and memory.
- **Configuration-driven**: `.env` controls behavior rather than hardcoded values.
- **Async-ready**: Designed for non-blocking operations.

## Core Components

### Config (`config/`)
- Loads environment variables.
- Exposes the `settings` singleton.
- Stores constants and defaults.

### Core (`core/`)
- `assistant.py`: Main orchestrator and session manager.
- `memory.py`: Conversation context and history.
- `response_processor.py`: Response formatting and validation.

### Services (`services/`)
- Abstracts LLM, speech, task, and notification workflows.
- Designed for future integration without core changes.

### Database (`database/`)
- Defines data models and persistence logic.
- Stores conversation history, tasks, reminders, and settings.

### UI (`ui/`)
- Placeholder for desktop/web UI integration.
- Web UI support available via `main.py --web`.

### Utils (`utils/`)
- Shared helpers, logging, and reusable decorators.
- Supports error handling, timing, retries, and sanitization.

## Project Status

### Completed Phases

- ✅ **Phase 1**: Architecture, core layer, database, configuration, assistant orchestration.
- ✅ **Phase 2**: LLM integration framework ready; Claude API support confirmed.
- ✅ **Phase 3**: Speech integration ready with voice input/output support.
- ✅ **Phase 4**: Task management and reminders are implemented and persist data.

### In-Progress / Next Phases

- ⏳ **Phase 5**: Long-term memory, embeddings, and knowledge base.
- ⏳ **Phase 6**: Settings management and user preferences UI.
- ⏳ **Phase 7**: Integration hooks (Google Calendar, Discord, WhatsApp).
- ⏳ **Phase 8**: Full desktop UI and advanced user experience.

## Current Capabilities

### Conversation
- Multi-turn message handling.
- Conversation context tracking.
- Response processing and formatting.
- History persistence in SQLite.

### Tasks and Reminders
- Task creation from natural language.
- Date parsing for due dates.
- Priority handling.
- Reminder scheduling.
- Persistent storage for tasks and reminders.

### Voice
- Speech-to-text input support.
- Text-to-speech output support.
- Configurable speech provider via `.env`.

### Configuration
- 40+ environment variables supported.
- Provider-agnostic design.
- No hardcoded credentials.

### Logging
- Unified console and file logging.
- Error handling and graceful fallback.
- Detailed runtime diagnostics.

## Database Schema Summary

### Models
- `ConversationMessage`: User and assistant messages with timestamps.
- `ConversationSession`: Session metadata and conversation grouping.
- `Task`: Tasks, due dates, priorities, and status.
- `Reminder`: Scheduled reminders and notification metadata.
- `Setting`: Key-value preferences store.
- `AssistantState`: Current assistant status and state data.

## Installation and Setup

### Dependencies

```bash
pip install -r requirements.txt
```

### Environment

```bash
copy .env.example .env
```

Edit `.env` for your provider and API key settings.

### Sample configuration values

- `LLM_PROVIDER=claude`
- `LLM_MODEL=claude-opus-4-1`
- `SPEECH_PROVIDER=google`
- `DEBUG_MODE=true`

## Web UI Integration

### Run the web interface

```bash
python main.py --web
```

Open `http://localhost:8000` to use the browser UI.

### Web UI features

- Real-time chat interface with AI responses.
- Visual status orb and system stats.
- Message history, typing indicator, and auto-scroll.
- Quick action buttons for diagnostics, reminders, translation, and more.
- Live performance dashboard with status gauges.
- Voice input support via browser microphone.

## Configuration Reference

After copying `.env.example`, configure the following variables as needed:

- `LLM_PROVIDER`
- `LLM_MODEL`
- `SPEECH_PROVIDER`
- `DEBUG_MODE`
- `ANTHROPIC_API_KEY`
- `OLLAMA_BASE_URL`
- `OLLAMA_MODEL`
- `SPEECH_API_KEY`

## Troubleshooting

- Ensure the virtual environment is activated.
- Reinstall dependencies:
  ```bash
  pip install -r requirements.txt
  ```
- Copy `.env.example` to `.env` if missing.
- Delete `zeno_data.db` to reset the database.
- Check `zeno.log` for runtime errors.
- Verify API keys are configured correctly.

## Project Statistics

- 2,100+ lines of clean code.
- 30+ project files.
- 6 database models.
- 3 main service areas.
- Full async architecture.
- Production-grade configuration and logging.

## File Inventory

### Root files
- `main.py` — entry point.
- `requirements.txt` — dependency list.
- `.env.example` — environment template.
- `README.md` — complete project documentation.

### Core directories
- `config/` — app configuration.
- `core/` — assistant logic.
- `database/` — persistence layer.
- `services/` — service abstractions.
- `ui/` — UI integration and web app.
- `utils/` — shared utilities.
- `tests/` — test scaffolding.

## Summary of Deleted Files

The following files were consolidated into this README and removed from the repository:
- `MANIFEST.md`
- `PHASE1_4_COMPLETION.md`
- `PHASE1_SUMMARY.md`
- `WEB_UI_COMPLETION.md`

## Next Steps

### Option 1: Deploy the current build
- Run `python main.py --web`
- Connect a browser interface.
- Use the assistant immediately.

### Option 2: Extend the assistant
- Add new LLM providers.
- Build a desktop UI with PyQt6.
- Add task calendar integration.
- Add long-term memory and embeddings.

### Option 3: Production hardening
- Add authentication.
- Enable HTTPS and CORS restrictions.
- Add request logging and monitoring.
- Add migration support for database schema changes.

## License

Private project.
