# SOLIDWORKS Agent

An autonomous AI agent that designs 3D parts in SOLIDWORKS. Describe a part with text, voice or a reference image. The agent writes and runs pywin32 code, looks at rendered views of its own work, and a critic agent checks the result against your request before it finishes. It runs on an isolated Windows machine, so it can be left alone on long designs.

Hackathon track: Open Track. See `AGENT.md` for models and stack and `SAFETY.md` for guardrails, kill switch and audit trail.

## Architecture

The agent follows the **evaluator-optimizer** pattern (described in Anthropic's "Building effective agents"): a generator builds the part, and an evaluator either accepts it or sends it back with feedback.

```mermaid
flowchart LR
    IN([User request<br/>text, voice, image]) --> UI[Chat UI]
    UI --> G
    subgraph LOOP[Evaluator-optimizer loop]
        G["Generator agent<br/>plans and writes pywin32 code"] -->|solution| E{"Critic agent<br/>checks rendered views<br/>and the model report"}
        E -->|rejected + feedback| G
    end
    G <-->|"run_python, look_at_model,<br/>save_design"| SW[("SOLIDWORKS<br/>on the VM")]
    E -->|accepted| OUT([Finished design])
    G --> MEM[("Saved runs, requests,<br/>trace and cost")]
```

| Part | What it does |
| --- | --- |
| Chat UI | Send text, voice or images. Watch every step live, see the running cost, press Stop. |
| Generator agent | Plans the part, builds it in small steps, checks a model report after each step. |
| Critic agent | Runs when the agent says it is done and ran code. Compares rendered views and the report with your request, then accepts or sends it back (up to 3 rounds). |
| Tools | `run_python`, `look_at_model`, `save_design`, plus memory tools for build history, saved code and your requests. |
| Memory and audit | `workspace/<design>/` keeps the trace, the exact code of every run, your requests and the cost. Long jobs restart in a fresh session that rebuilds its picture from this record. |
| Tracing | LangSmith records every model call and tool call. |

### Where it runs

```mermaid
flowchart TB
    subgraph Y[Your computer]
        B[Browser or Remote Desktop]
    end
    subgraph V["Isolated Windows VM (the sandbox)"]
        APP[Chat UI and agent] --> SW[SOLIDWORKS]
        APP --> FS[("workspace and<br/>saved_designs")]
    end
    B <--> APP
    APP --> OR[OpenRouter models]
    APP -.-> LS[LangSmith traces]
```

## Run it on a virtual machine

For long-running tasks, run everything on a cloud Windows VM instead of your own computer.

- **It is a sandbox.** The agent controls Windows through pywin32, so a buggy or misbehaving agent could do real damage. On a VM, the worst case is limited to a machine that holds nothing else of yours.
- **It keeps working when your laptop does not.** A power cut or a flat battery on your computer does not stop a job running in the cloud.
- **It is not magic.** A VM can still be stopped or deleted, so turn off auto-shutdown for long jobs, keep nothing personal on it, and restrict its outbound network access where you can.

## What you need

- Windows with SOLIDWORKS installed and activated. Students can download and install it here: https://www.solidworks.com/product/students
- Python 3.10 or newer.
- **OpenRouter API key** (https://openrouter.ai). A typical design costs well under a few dollars. The UI shows the running cost and `MAX_COST_USD` stops the agent at a hard cap (default 5 dollars).
- **LangSmith API key** (https://smith.langchain.com, free account) for traces. Traces include prompts, code and images, so set `LANGSMITH_TRACING=false` if you want everything to stay on the machine.

## Setup (about 10 minutes)

1. Install SOLIDWORKS from the link above and open it once so it is signed in and activated.
2. Clone this repo and open a terminal in its folder.
3. `python -m venv venv` then `venv\Scripts\activate`
4. `pip install -r requirements.txt`
5. Copy `.env.example` to `.env` and set `OPENROUTER_API_KEY` and `LANGSMITH_API_KEY`.
6. `python src\app.py`
7. Open http://127.0.0.1:8000 in the browser on the same machine.

Add a reference image if you can: results land much closer to what you picture. The mic button sends speech to the model for transcription (the browser needs microphone access).

## Saving designs

Nothing is written to the computer unless you ask. End your request with something like "save it as a STEP file", and the agent saves into `saved_designs/` (formats: `sldprt`, `step`, `stl`). The agent cannot save on its own, and it never overwrites an existing file.

## Layout

- `src/app.py`: web server for the chat UI. `src/static/index.html`: the UI.
- `src/core.py`: agent, critic, tools, guardrails, cost tracking, event log.
- `src/sw_prelude.py`, `src/inspect_model.py`, `src/capture_views.py`, `src/save_design.py`: run against SOLIDWORKS (connect, report on the model, render views, save).
- `skills.md`: design principles the agent reads before each design.
- `workspace/`: one folder per design with the trace, code of every run, your requests and the cost (git-ignored).
- `saved_designs/`: files the agent saved when you asked (git-ignored).
- `langgraph.json`: optional, for inspecting the agent in LangGraph Studio (`langgraph dev`).

## Limits

SOLIDWORKS is required to run a design end to end. For a look without it, see `examples/sample-run/` (a recorded trace) and the demo video.