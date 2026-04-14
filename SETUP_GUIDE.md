# Zeno Setup Guide - Phases 2-4

Complete setup instructions for using Zeno with Claude, Speech, and Tasks.

---

## Quick Start (Claude Only - 2 minutes)

### 1. Install Dependencies
```bash
cd d:\Creation\ZenoV4
pip install -r requirements.txt
```

### 2. Configuration Already Set
```bash
# .env is already configured with Claude API key ✅
# Just verify Claude works:
python test_claude.py
```

### 3. Run Interactive Mode
```bash
python main.py
```

```
You: Hello Claude
Assistant: Hello! How can I help you today?

You: What is artificial intelligence?
Assistant: Artificial intelligence refers to computer systems...

You: Create a task to review code tomorrow at 9am
Assistant: I can help you organize that...

You: exit
```

Done! Claude is working.

---

## Optional: Setup Ollama for Local Models

If you want to use **deepseek-r1:7b** locally (free, private, no API key):

### 1. Install Ollama
- Download from [ollama.ai](https://ollama.ai)
- Follow installation for your OS

### 2. Pull the Model
```bash
ollama pull deepseek-r1:7b
```

This downloads ~4-5 GB. Takes 5-10 minutes depending on internet.

### 3. Start Ollama Server
```bash
ollama serve
```

Leave this running in a terminal. You should see:
```
listening on 127.0.0.1:11434
```

### 4. Configure Zeno for Ollama
Edit `.env`:
```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=deepseek-r1:7b
```

### 5. Test It
```bash
python test_claude.py
```

You'll see:
```
LLM Provider initialized: ollama
Claude API Health: OK
```

### 6. Use It
```bash
python main.py
```

Same interface, but now running locally!

---

## Optional: Setup PyAudio for Voice Input

Voice input requires PyAudio hardware library.

### Windows
```bash
pip install pipwin
pipwin install pyaudio
```

### Mac
```bash
brew install portaudio
pip install pyaudio
```

### Linux
```bash
sudo apt-get install portaudio19-dev
pip install pyaudio
```

### Test It
```bash
python main.py
# Then type: voice
# [microphone will listen]
```

If it fails, voice input just won't work, but text will. TTS (speaking) works offline without PyAudio.

---

## Commands in Interactive Mode

```
Text:
  any text     → Send as message to Claude
  exit         → Quit application
  history      → Show conversation memory
  task [desc]  → Create a task from description

Voice (if PyAudio installed):
  voice        → Listen to spoken input, get spoken response
  (Requires microphone and speakers)
```

---

## Switching Providers

### Claude → Ollama
```env
# Change this in .env:
LLM_PROVIDER=ollama
```

No code changes needed! Everything works the same.

### Ollama → Claude
```env
LLM_PROVIDER=claude
```

Switch back instantly.

### Add OpenAI Later
```env
LLM_PROVIDER=openai
OPENAI_API_KEY=your_key_here
```

Code already supports it!

---

## Configuration Reference

### .env Variables

**LLM Settings**:
- `LLM_PROVIDER` - Which service: `claude`, `ollama`, `openai`
- `LLM_MODEL` - Model name
- `LLM_TEMPERATURE` - Creativity (0-1, default 0.7)
- `LLM_MAX_TOKENS` - Response length limit

**APIs**:
- `ANTHROPIC_API_KEY` - Claude (provided ✅)
- `OPENAI_API_KEY` - OpenAI (if using)

**Ollama**:
- `OLLAMA_BASE_URL` - Server address (default localhost:11434)
- `OLLAMA_MODEL` - Model name (default deepseek-r1:7b)

**Speech**:
- `SPEECH_PROVIDER` - `system` (default)
- `TTS_RATE` - Words per minute (default 150)
- `STT_LANGUAGE` - Language code (default en-US)

**Database**:
- `DATABASE_URL` - SQLite path (default local file)

**Other**:
- `APP_NAME` - Display name
- `DEBUG_MODE` - Verbose logging (false by default)
- `TIMEZONE` - For reminders (UTC by default)

---

## Troubleshooting

### Claude says "Not Found Error"
**Problem**: API key works but model name is wrong

**Solution**: Check valid models in Anthropic documentation, or try:
- `claude-opus-4-1`
- `claude-3-sonnet-20240229`
- `claude-3-haiku-20240307`

### Ollama: "Cannot connect"
**Problem**: Ollama server not running

**Solution**: In another terminal, run:
```bash
ollama serve
# Should show: listening on 127.0.0.1:11434
```

### Voice input not working
**Problem**: PyAudio not installed

**Solution**: Either install PyAudio (see above) or just use text mode.
Text works fine without voice.

### "Module not found" errors
**Problem**: Dependencies not installed

**Solution**:
```bash
pip install -r requirements.txt
```

### Database errors
**Problem**: Corruption or permission issues

**Solution**:
```bash
# Delete the database and restart (it recreates)
rm zeno_data.db
python main.py
```

---

## Tips & Tricks

### Use Ollama for Development
- Free (no API keys)
- Private (runs locally)
- Fast (after downloading model)
- Good for testing

### Use Claude for Production
- More intelligent responses
- Faster (fewer tokens)
- Costs ~$0.01 per chat
- Best for end users

### Keyboard Shortcuts (coming in Phase 8)
- Ctrl+L - Clear screen
- Ctrl+S - Save conversation
- Ctrl+H - Show history

### For LLM Customization
Edit `.env`:
```env
LLM_TEMPERATURE=1.0    # More creative
LLM_MAX_TOKENS=4000    # Longer responses
```

Reload and restart `python main.py`

---

## Next Steps

1. ✅ Claude working? Great!
2. Want voice? Install PyAudio
3. Want local models? Install Ollama
4. Ready for UI? Check Phase 8 docs
5. Want custom integrations? See Phase 7 docs

---

## File Structure Reference

```
ZenoV4/
├── .env                    ← Your configuration (edited)
├── main.py                 ← Run this
├── requirements.txt        ← Dependencies
├── services/
│   ├── llm_service.py      ← Claude/Ollama/OpenAI
│   ├── speech_service.py   ← Voice I/O
│   └── task_service.py     ← Tasks & reminders
├── core/
│   ├── assistant.py        ← Main orchestrator
│   ├── memory.py           ← Conversation context
│   └── response_processor.py
├── database/
│   ├── models.py           ← Data schema
│   └── db_manager.py       ← Database ops
├── config/
│   └── settings.py         ← Load from .env
└── PHASES24_SUMMARY.md     ← What you just got
```

---

## Support

**Issue in Claude?** Check API key in .env
**Issue in Ollama?** Check server is running
**Issue in Voice?** Check PyAudio installation
**Issue in Tasks?** Restart application

For detailed logs, set in .env:
```env
DEBUG_MODE=true
LOG_LEVEL=DEBUG
```

Then check `zeno.log` for details.

---

**Status**: Ready to use ✅  
**LLM**: Claude working ✅  
**Tasks**: Working ✅  
**Voice**: Ready (optional) ✅  
