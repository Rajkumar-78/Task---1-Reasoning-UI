import asyncio, json, uuid
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .agent import run_agent, resolve_approval

app = FastAPI(title="Business Operations Agent - Reasoning UI", version="1.0.0")
app.mount("/static", StaticFiles(directory="app/static"), name="static")
RUNS = {}
ACTIONS = {}

class GoalRequest(BaseModel):
    goal: str = Field(min_length=3, max_length=500)

class DecisionRequest(BaseModel):
    approved: bool

@app.get("/", response_class=HTMLResponse)
def home():
    with open("app/static/index.html", encoding="utf-8") as f:
        return f.read()

@app.post("/api/runs")
async def create_run(payload: GoalRequest):
    run_id = str(uuid.uuid4())
    result = run_agent(payload.goal)
    RUNS[run_id] = result
    if result["status"] == "pending_approval":
        action_id = str(uuid.uuid4())
        ACTIONS[action_id] = {"run_id": run_id, "action": result["pending_action"], "status": "pending"}
        result["pending_action"]["id"] = action_id
    return {"run_id": run_id, **result}

@app.get("/api/runs/{run_id}/events")
async def events(run_id: str):
    if run_id not in RUNS:
        raise HTTPException(404, "Run not found")
    async def event_stream():
        result = RUNS[run_id]
        for index, step in enumerate(result["steps"]):
            yield f"event: step\ndata: {json.dumps({'index': index, **step})}\n\n"
            await asyncio.sleep(0.35)
        yield f"event: summary\ndata: {json.dumps({k:v for k,v in result.items() if k != 'steps'})}\n\n"
        yield "event: done\ndata: {}\n\n"
    return StreamingResponse(event_stream(), media_type="text/event-stream",
                             headers={"Cache-Control":"no-cache", "X-Accel-Buffering":"no"})

@app.post("/api/actions/{action_id}/decision")
def decide(action_id: str, payload: DecisionRequest):
    action = ACTIONS.get(action_id)
    if not action:
        raise HTTPException(404, "Action not found")
    if action["status"] != "pending":
        raise HTTPException(409, "This action has already been decided")
    action["status"] = "approved" if payload.approved else "rejected"
    outcome = resolve_approval(payload.approved, action["action"])
    action["outcome"] = outcome
    return outcome

@app.get("/api/health")
def health():
    return {"status": "ok"}
