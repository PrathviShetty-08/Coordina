# Co-ordina: I built an AI operations layer for the friend who organizes everything

> **Co-ordina turns chaotic event-team messages into tasks, responsibilities, deadlines and conflict alerts.**

## The person

I built Co-ordina for a friend who helps coordinate college events. Their problem wasn't a lack of productivity apps. It was that the real plan lived inside a stream of messages: “I'll handle this”, “someone bring that”, “I can come after 3”, “we need two more volunteers”.

Important information was present, but scattered.

## The idea

Co-ordina lets the organizer paste those messages into one workspace. An open-weight model running locally extracts the operational information and returns structured data. Co-ordina then turns that data into a dashboard and flags potential conflicts.

```text
messy messages
      ↓
local open-weight model
      ↓
tasks · people · deadlines · availability
      ↓
conflict engine
      ↓
actionable dashboard
```

## Why open AI mattered

This isn't a chatbot with an open model attached to it. The model performs the central language-understanding step that makes the product possible.

Local inference also changes the privacy story. Event coordination can contain names, schedules and private conversations. With a local model, the organizer can keep that information on their own laptop instead of sending every message to a closed API.

The inference layer is configurable, so the model can be swapped without rebuilding the rest of the application.

## What I built

- message-to-task extraction
- responsibility extraction
- deadline extraction
- availability context
- deterministic conflict warnings
- event persistence with SQLite
- a responsive event dashboard

## Tech stack

- Python
- Flask
- SQLite
- HTML/CSS/JavaScript
- Ollama
- Gemma 3 4B

## What I learned

The interesting part wasn't getting an LLM to produce text. It was getting the model to produce information that software could reliably use.

That led me to separate the system into two layers: the model interprets messy language; application code validates, stores and reasons over the structured result.

## Limitations

Co-ordina is deliberately an MVP. It does not connect directly to messaging platforms or calendars, and its conflict engine surfaces issues for a human to verify rather than automatically changing assignments.

## The handoff

The most important test is whether the friend it was built for actually finds it useful. After the first demo, I'll include their feedback here, including what they asked me to change.

## Links

- GitHub: [add repository]
- Demo: [add demo link if deployed]
- Demo video: [add video]
