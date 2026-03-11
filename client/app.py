import asyncio
from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from .agent import HRAgent

app = FastAPI(title="HR-ASSIST Production API", description="Webhook API for autonomous HR workflows")

class OnboardingRequest(BaseModel):
    name: str
    role: str
    department: str
    services: list[str] = ["Email", "Slack", "GitHub", "Jira"]

async def run_onboarding_background(req: OnboardingRequest):
    agent = HRAgent()
    await agent.connect()
    try:
        instruction = (
            f"Please fully onboard a new employee named '{req.name}'. "
            f"Their role is '{req.role}' in the '{req.department}' department. "
            f"They will need the following IT services provisioned: {', '.join(req.services)}. "
            f"Finally, send them the 'Welcome to the Team!' email template."
        )
        result = await agent.run_workflow(instruction)
        print(f"\\nBackground workflow finished: {result}\\n")
    except Exception as e:
        # TODO: Add proper error monitoring/Sentry here later
        print(f"\\nWorkflow failed: {e}\\n")
    finally:
        await agent.cleanup()

@app.post("/api/onboarding/trigger")
async def trigger_onboarding(req: OnboardingRequest, background_tasks: BackgroundTasks):
    """
    Webhook endpoint to trigger an LLM-driven onboarding workflow asynchronously.
    """
    background_tasks.add_task(run_onboarding_background, req)
    return {"status": "success", "message": f"Agentic onboarding workflow triggered for {req.name}. It will complete in the background."}

@app.get("/api/onboarding/status/{employee_id}")
async def get_status(employee_id: int):
    """
    Check the onboarding status and audit trail of an employee.
    """
    agent = HRAgent()
    await agent.connect()
    try:
        report = await agent.session.call_tool("get_onboarding_status", arguments={"employee_id": employee_id})
        status_text = report.content[0].text if report.content else str(report)
        return {"employee_id": employee_id, "report": status_text}
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))
    finally:
        await agent.cleanup()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
