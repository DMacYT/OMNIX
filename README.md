# OMNIX AI

**OMNIX** is a local-first AI desktop assistant for Windows. The application is our project; local inference is currently provided by [Ollama](https://ollama.com/).

## Current features
- Local model inference through Ollama's HTTP API.
- Streaming responses with a Stop button.
- Multiple conversations saved in SQLite.
- Rename and delete conversations.
- Built-in model manager: download, list, and remove local models.
- Persistent system instructions and temperature settings.
- No cloud API key, subscription, or per-message fee.

> OMNIX is currently an application/platform, not a foundation model trained from scratch. A model such as Qwen is a third-party base model. The long-term plan is to create an OMNIX-tuned model using a properly licensed base model and our own curated dataset.

## Requirements
- Windows 10/11 (64-bit).
- Python 3.10 or newer.
- [Ollama for Windows](https://ollama.com/download).

## Quick start
1. Install Python and Ollama.
2. Run `install.bat`.
3. Run `start.bat`.
4. In OMNIX, open **Models**, enter a model name such as `qwen3:4b`, and click **Download**.
5. Select the downloaded model and start chatting.

You can also download a model in a terminal:
```powershell
ollama pull qwen3:4b
```

## Settings
- **System instructions:** persistent behavior guidance sent with each new request.
- **Temperature:** controls response variability (0.0–2.0).
- **Stop:** requests cancellation of the current streamed response.

## Project layout
```
OMNIX/
├── app/
│   ├── database.py
│   └── main_window.py
├── core/
│   └── ollama_client.py
├── training/
│   ├── README.md
│   ├── dataset.example.jsonl
│   └── validate_dataset.py
├── install.bat
├── main.py
└── requirements.txt
```

## Building an OMNIX model
The model roadmap is deliberately separated into stages:
1. Select an open-weight base model and verify its license and redistribution terms.
2. Build and review a high-quality instruction dataset.
3. Validate and deduplicate the dataset.
4. Fine-tune the base model (for example, with LoRA/QLoRA where hardware permits).
5. Evaluate it against a held-out test set before naming a release OMNIX.
6. Package the resulting model for local inference through Ollama.

A fine-tuned OMNIX model would be our own trained derivative, but it would still be based on the selected upstream model. Training a foundation model from random initialization is a separate, much larger research and compute project.

See [training/README.md](training/README.md) for the dataset format and workflow.

## Notes
- "No limits" means no service-imposed message quota. Speed, context length, model quality, and concurrency still depend on your hardware and selected model.
- First model download requires an internet connection. Once downloaded, inference can run locally.
- Do not put passwords, private keys, or sensitive personal data into training datasets.

## Roadmap
- [x] Local chat foundation
- [x] Streaming output and stop control
- [x] SQLite conversation history
- [x] Rename and delete conversations
- [x] Persistent system prompt and temperature
- [x] Local model download/removal manager
- [ ] Markdown and code rendering
- [ ] Drag-and-drop document ingestion
- [ ] Image generation integration
- [ ] Dataset curation and model fine-tuning
- [ ] Automated evaluation suite
- [ ] Windows installer

## License
MIT
