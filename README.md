# ChecKit API

Refactored and modularized version of the ChecKit API.

## Structure
- `main.py`: Entry point.
- `api/`: FastAPI routes.
- `agents/`: ADK Agents and Runners.
    - Each subagent has its own folder containing:
        - `agent.py`: Agent definition.
        - `instructions.py`: The long instruction/prompt string.
        - `tools.py`: (Optional) Custom tools for the agent.
- `core/`: Config, database, and logging.
- `services/`: External services (WhatsApp, Metadata, Shortener).
- `utils/`: Helper functions.

## Setup
1. Copy `.env.example` to `.env` and fill in the values.
2. Install dependencies: `pip install -r requirements.txt`
3. Run the server: `python main.py`
