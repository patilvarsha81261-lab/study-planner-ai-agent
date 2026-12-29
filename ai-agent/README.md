# Module 05: Study-Planner AI Agent

## Run
    python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env        # add your key and model
    python test_agent.py
    python agent.py

Try: "Check tomorrow's weather in Pune. If rain is likely, add a task to carry an umbrella."
Then: "What did I just ask you?" (memory) and "Mark task 1 done" (approval).

## 1. Chatbot vs agent
A chatbot replies with text. An agent is given a goal, chooses actions, uses tools,
reads the results and repeats until done. **State** is what it tracks while working.
Here: the current turn's messages, saved conversation memory and the task table.

## 2. Tool calling and workflow
The model receives each tool's name and JSON schema. It does not run anything: it asks
for a call, and our code validates and runs it, then returns the result.

    Understand task -> Decide action -> Use tool -> Process result -> Respond
                            ^______________________________|

External API: Open-Meteo (weather). Database: SQLite (tasks, memory).

## 3. Memory, frameworks, safety
Short-term memory is the current message list. Long-term memory is the last 8 turns in SQLite.

| Option | Good for |
|---|---|
| Plain Python (used here) | Learning; every step is visible |
| LangGraph | Branching, stateful workflows |
| CrewAI | Several role-based agents |
| OpenAI Agents SDK | Lightweight tools and handoffs |

Safeguards: tool allowlist, argument validation, 6-step limit, rate limit,
approval before changing a task's status, no `eval`.

Limitations: the model can pick the wrong tool or invent facts; prompt injection is
reduced, not solved; adding tasks needs no approval; single local user; old memory is
dropped; chat text is sent to the LLM provider and stored unencrypted in `agent.db`.

## Web app with animations
    pip install -r requirements.txt
    python app.py hash     # paste both printed lines into .env, replacing the empty ones
    python app.py          # open http://127.0.0.1:5000
    python test_app.py

Animations: message entrance, typing dots, five-step progress and button press.
The step animation replays the tools after the reply arrives; it is not a live stream.
In the web app, task completion is approved with the checkbox.
