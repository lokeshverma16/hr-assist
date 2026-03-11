# HR-ASSIST (Agentic HR Automation System)

I built this project to explore how **Agentic AI** and the emerging **Model Context Protocol (MCP)** can be used to fully automate complex backend workflows—specifically focusing on employee onboarding.

Instead of writing a rigid script, this system uses an autonomous LLM agent that dynamically plans its steps, determines which tools to call, and executes them in order to achieve a high-level goal (like "Onboard Jane as a Senior Engineer"). 

## Key Features

1. **Agentic LLM-Driven Workflow Automation**: A custom autonomous AI agent (`client.agent.HRAgent`) built with OpenAI's asynchronous API that dynamically plans and executes tasks via function calling.
2. **MCP Tool Server**: A standalone Model Context Protocol server (`hr_mcp_server.server.mcp`) exposing deterministic, strictly typed HR tools (e.g., `create_employee_record`, `provision_it_accounts`).
3. **Secure Client-Server Architecture**: The agent communicates with the MCP HR tools via `stdio`, executing multi-step onboarding tasks and maintaining state in an embedded SQLite database.
4. **Production API Simulation**: A FastAPI-based webhook receiver (`client.app.app`) that accepts incoming onboarding triggers and routes them gracefully to the background running LLM agent.

## Architecture

```text
hr-assist/
├── hr_mcp_server/
│   ├── server.py        # The MCP Server defining the tools
│   └── hr_database.db   # (Generated) SQLite DB for state
├── client/
│   ├── agent.py         # The intelligent autonomous agent wrapper
│   └── app.py           # The FastAPI production endpoint
├── requirements.txt
├── .env                 # (Create from .env.example) Environment variables
└── README.md
```

## Running the Project Locally

### 1. Setup Environment
```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Credentials
Copy the `.env.example` file to create a `.env` file:
```bash
cp .env.example .env
```
Fill in your OpenAI API Key inside `.env`:
```env
OPENAI_API_KEY=sk-proj-...
```

### 3. Start the API Server
Launch the FastAPI application:
```bash
python -m uvicorn client.app:app --reload
```
The server will start on `http://127.0.0.0:8000`.

### 4. Trigger an Onboarding Workflow
Send an HTTP POST request to simulate a webhook hit from another HR platform:

```bash
curl -X POST "http://127.0.0.1:8000/api/onboarding/trigger" \
     -H "Content-Type: application/json" \
     -d '{
           "name": "Jane Developer",
           "role": "Senior Engineer",
           "department": "Engineering",
           "services": ["GitHub", "Jira", "Slack"]
         }'
```

Watch your console where the FastAPI server is running. You will see the agent planning the execution, calling the MCP Server tools, logging into the database, and responding with a clear summary.

You can verify the status and audit trailing directly via the API:
```bash
curl "http://127.0.0.1:8000/api/onboarding/status/1"
```

## Future Improvements / TODOs
* **Database Migration**: Currently using SQLite for simplicity; plan to migrate to PostgreSQL for better concurrency handling.
* **Error Monitoring**: Add Sentry integration in `app.py` to catch background workflow failures gracefully.
* **Frontend Dashboard**: Build a simple React/Next.js dashboard to visualize the audit logs and trigger onboardings directly from a UI instead of curl commands.
