# OMNIX AI

**OMNIX** is a local-first AI desktop workspace for Windows. OMNIX owns the interface, chat workflow, local knowledge base, conversation storage, and model-management experience. The current local inference provider is [Ollama](https://ollama.com/).

> **Model transparency:** OMNIX is currently an application/platform, not a foundation model trained from scratch. Qwen and other downloaded models are third-party models. The project includes a dataset workflow for a future OMNIX fine-tune; no custom-trained OMNIX model is shipped yet.

## Highlights

- Local AI chat with streamed responses and cancellation.
- Native local image generation through OMNIX Image Engine (Diffusers + CUDA PyTorch).
- Markdown-style formatting, headings, lists, inline code and fenced code blocks.
- Syntax highlighting for common programming languages via Pygments.
- Conversation history in a local SQLite database.
- Search across conversation titles and message content.
- Rename, delete and export conversations.
- Export a reviewed conversation as a JSONL training example.
- Built-in model library: download, list, switch and remove models.
- Local Knowledge Base: import TXT, Markdown, source code, JSON, CSV, HTML and PDF files.
- Simple keyword retrieval adds relevant local document excerpts to prompts.
- Persistent system prompt, temperature and context-window settings.
- No cloud API key or per-message service fee.

## Requirements

- Windows 10/11, 64-bit.
- Python 3.10 or newer (64-bit recommended).
- [Ollama for Windows](https://ollama.com/download).
- Internet connection for initial package/model downloads. After models are downloaded, chat inference can run offline.

## Installation

1. Install 64-bit Python from https://www.python.org/downloads/. During setup, enable **Add Python to PATH**.
2. Install Ollama from https://ollama.com/download and complete its setup.
3. Download this repository using **Code → Download ZIP** and extract it.
4. Open the extracted `OMNIX` folder.
5. Double-click `install.bat`. It creates a local virtual environment and installs the Python dependencies.
6. Double-click `start.bat`.
7. In OMNIX, open **Models**, enter `qwen3:4b` (or another Ollama model name), and press **Download**.
8. Select the model in the top bar and start chatting.

You can also download the first model from PowerShell:
```powershell
ollama pull qwen3:4b
```

## Workspace guide

### Chat
- Press **Ctrl+Enter** to send.
- Press **Ctrl+N** to create a conversation.
- Press **Ctrl+F** to focus conversation search.
- Press **Ctrl+E** to export the current conversation.
- Use **Stop** to cancel a streamed response.
- Use the three-dot menu beside a conversation to rename or delete it.

### Model library
Open **Models** to download a model, view installed models, or remove one. Model files are stored and managed by Ollama, not inside the repository folder.

### Image Studio
Open **Images** and click **Install / repair Image Engine**. OMNIX installs CUDA-enabled PyTorch and Diffusers into its existing virtual environment. Restart OMNIX after setup. The first generation downloads the Stable Diffusion 1.5 model automatically; model files are cached under the repository's `models/huggingface` folder, and generated images plus prompt metadata are saved under `generated_images`. This engine runs locally on an NVIDIA GPU and does not use Ollama or ComfyUI. The installer uses the PyTorch CUDA 12.8 wheel index; a recent NVIDIA driver is required.

### Knowledge Base
Open **Knowledge** → **Add documents** to import local reference material. OMNIX stores extracted text in its local SQLite database and searches for matching terms when you ask a question. This is lightweight keyword retrieval, not a full vector database or guaranteed semantic search. PDF support uses text extraction; scanned image-only PDFs need OCR and are not currently indexed.

### Settings
- **System instructions:** persistent behavior guidance sent with each request.
- **Temperature:** response variability from 0.0 to 2.0.
- **Conversation context:** number of latest messages sent to the model. Larger context can use more RAM/VRAM and may slow generation.

### Export and model dataset
Export a conversation as Markdown for your own records, or as JSONL to use as a *candidate* training example. Review and clean every exported example before using it. Do not include private information or content you do not have permission to use.

## Local data and privacy

- Conversation history, settings and imported knowledge are stored in `%LOCALAPPDATA%\\OMNIX\\omnix.db`.
- Downloaded model weights are stored by Ollama in its own model directory.
- Chat prompts are sent to the local Ollama service on `http://localhost:11434`; the app does not need a cloud AI API.
- Imported documents remain on the PC in the local OMNIX database. Avoid importing secrets or confidential files unless you understand and accept that local storage.

## Creating an OMNIX model

The practical first goal is an **OMNIX fine-tune**:
1. Choose an open-weight base model and verify its license and redistribution terms.
2. Curate original, high-quality instruction examples.
3. Validate and deduplicate JSONL records.
4. Split data into training and held-out evaluation sets.
5. Fine-tune using a suitable method such as LoRA/QLoRA if the chosen model and GPU memory allow it.
6. Evaluate correctness, instruction following, safety, and regressions.
7. Package a compatible model for local inference.

A fine-tuned model would be an OMNIX-trained derivative, not a model created from random initialization. A foundation model trained from scratch is a separate research project requiring much larger datasets and compute resources.

See [training/README.md](training/README.md).

## Troubleshooting

- **Ollama unavailable:** launch Ollama from the Start menu, wait a few seconds, then press the refresh button next to the model selector.
- **No model installed:** open **Models** and download one, or run `ollama pull qwen3:4b`.
- **Python not found:** reinstall 64-bit Python and enable **Add Python to PATH**, then rerun `install.bat`.
- **Dependency/install error:** open PowerShell in the OMNIX folder and run `.venv\\Scripts\\python.exe -m pip install -r requirements.txt`.
- **Slow responses:** try a smaller quantized model and reduce the context limit in Settings. Performance depends on the model, RAM, VRAM and GPU support.

## Project structure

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
│   ├── validate_dataset.py
│   └── build_dataset.py
├── tests/
│   └── test_database.py
├── install.bat
├── start.bat
├── main.py
└── requirements.txt
```

## Roadmap

- [x] Local chat and streamed generation
- [x] Chat history, search, rename and delete
- [x] Model download/removal manager
- [x] Markdown and code rendering
- [x] Local document knowledge base
- [x] Conversation export and JSONL example export
- [x] Configurable system prompt, temperature and context
- [x] Dataset validation and preparation tools
- [ ] Better semantic retrieval and chunking
- [x] ComfyUI image generation integration
- [ ] Fine-tuning experiments and evaluation
- [ ] OMNIX model release
- [ ] Packaged Windows installer

## License

MIT
