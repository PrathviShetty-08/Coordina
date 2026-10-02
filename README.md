# Co-ordina

**Turn event chaos into coordinated action.**

Co-ordina is a local-first AI event operations assistant built for the Hacktoberfest 2026 Weekend Challenge: **Build for a Friend**.

It takes the messy messages that student event organizers actually receive and turns them into:

- actionable tasks
- responsible people
- deadline information
- availability context
- potential conflicts

## Why open-weight AI is central

The core transformation is performed by a local open-weight model:

`messy communication → structured event data`

The application then applies deterministic validation and conflict rules to that structured output. The model is therefore part of the product's core workflow, not a decorative chatbot.

The default setup uses **Gemma 3 4B through Ollama**. The model is configurable through `OLLAMA_MODEL`, so the inference layer can be swapped without rewriting the application.

## Architecture

```text
Browser
  ↓
Flask API
  ↓
Ollama / open-weight model
  ↓
Structured JSON
  ↓
Validation + conflict engine
  ↓
SQLite
  ↓
Co-ordina dashboard
```

## Run on Windows 11

### 1. Create the environment

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, you can instead run the venv's Python directly or use Command Prompt.

### 2. Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Install Ollama and the model

Install Ollama from its official website, then in PowerShell:

```powershell
ollama pull gemma3:4b
```

Test it:

```powershell
ollama run gemma3:4b
```

### 4. Start Co-ordina

Open another terminal in the project folder:

```powershell
.\.venv\Scripts\Activate.ps1
python app.py
```

Then open `http://127.0.0.1:5000`.

### 5. If you want a different compatible local model

Set an environment variable before starting Flask:

```powershell
$env:OLLAMA_MODEL="your-model-name"
python app.py
```

## Demo input

```text
Rahul will handle registration and send the final list by 10 AM.
Ananya, please get the projector before 2 PM.
Kiran can only come after 3 PM, so don't assign her anything before then.
We need two volunteers for stage management tomorrow morning.
Rahul can also manage certificates, but the certificate files need to be ready by 10 AM.
```

Click **Organize with AI**.

## MVP

1. Message → tasks
2. People → responsibilities
3. Natural-language deadlines
4. Availability context
5. Conflict detection
6. Dashboard
7. Local SQLite event storage

## Design decisions

### AI vs deterministic logic

The model handles language understanding: extracting entities, tasks, responsibilities and temporal phrases.

Python handles predictable application logic: validation, persistence and conflict checks.

This makes the system easier to inspect and less likely to let a model silently change an organizer's plan.

### Local-first

Event messages may contain names, schedules and private coordination details. Running inference locally means the organizer can keep the central AI step on their own machine instead of sending every message to a closed hosted API.

## Limitations

- Deadline normalization is intentionally conservative.
- Conflict detection is a warning system, not an automatic scheduler.
- WhatsApp/Discord integrations are intentionally outside the MVP.
- The fallback parser exists only so the UI can be demonstrated if Ollama is unavailable; the challenge demo should use the local model.

## Roadmap

- event timeline
- Kanban task board
- calendar export
- team member profiles
- editable AI extraction
- evaluation dataset and extraction metrics
- model comparison
- optional hosted deployment

## License

MIT
