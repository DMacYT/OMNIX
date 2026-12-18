# OMNIX AI

**OMNIX** is a local-first AI desktop assistant for Windows. Version 0.1 starts with a native desktop chat powered by [Ollama](https://ollama.com/).

## Features in v0.1
- Local model inference through Ollama's HTTP API.
- Streaming responses.
- Multiple conversations saved in SQLite.
- Conversation history and model selection.
- Configurable Ollama server URL.
- No cloud API key, subscriptions, or per-message fees.

> "No limits" means no service-imposed message quota. Actual model quality, context length, speed, and concurrency depend on your hardware and the model you install.

## Requirements
- Windows 10/11 (64-bit).
- Python 3.10 or newer.
- [Ollama for Windows](https://ollama.com/download).
- A model downloaded in Ollama. The starter model is `qwen3:4b`.

## Quick start
1. Install Python and Ollama.
2. Open a terminal and download the starter model:
   ```powershell
   ollama pull qwen3:4b
   ```
3. Make sure Ollama is running. Usually it starts automatically with Windows.
4. Double-click `install.bat` once.
5. Double-click `start.bat`.

Or run manually:
```powershell
py -m venv .venv
.venv\\Scripts\\activate
py -m pip install -r requirements.txt
py main.py
```

## Project layout
```
OMNIX/
├── app/
│   ├── __init__.py
│   ├── database.py
│   └── main_window.py
├── core/
│   ├── __init__.py
│   └── ollama_client.py
├── assets/
├── .gitignore
├── install.bat
├── main.py
├── requirements.txt
└── start.bat
```

## Troubleshooting
- **Cannot connect to Ollama:** launch Ollama and check that `http://localhost:11434` opens.
- **Model not found:** run `ollama pull qwen3:4b`, or select another installed model in the app.
- **Slow responses / out of memory:** try a smaller model, close GPU-heavy applications, or reduce the context length in a future settings update.

## Roadmap
- [x] Local chat foundation
- [x] Streaming output
- [x] SQLite conversation history
- [x] Model picker
- [ ] Markdown/code rendering
- [ ] Image generation integration
- [ ] Image and document understanding
- [ ] Fine-tuning / custom knowledge tools
- [ ] Windows installer

## License
MIT
