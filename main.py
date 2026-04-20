from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import re
from collections import defaultdict

app = FastAPI(title="Agent Discovery Platform")

agents: dict[str, dict] = {}          
usage_log: dict[str, int] = defaultdict(int)   
seen_request_ids: set[str] = set()    

class AgentCreate(BaseModel):
    name: str
    description: str
    endpoint: str

class UsageLog(BaseModel):
    caller: str
    target: str
    units: int
    request_id: str

def extract_tags(description: str) -> list[str]:
    stop_words = {
        "a", "an", "the", "and", "or", "is", "are", "was", "were",
        "it", "its", "from", "to", "of", "in", "on", "for", "with",
        "that", "this", "can", "be", "by", "at", "as", "into"
    }
    words = re.findall(r'\b[a-zA-Z]{3,}\b', description.lower())
    tags = list(dict.fromkeys(w for w in words if w not in stop_words))
    return tags[:5] 

@app.post("/agents", status_code=201)
def add_agent(agent: AgentCreate):
    tags = extract_tags(agent.description)
    agents[agent.name] = {
        "name": agent.name,
        "description": agent.description,
        "endpoint": agent.endpoint,
        "tags": tags
    }
    return {"message": f"Agent '{agent.name}' registered successfully.", "tags": tags}


@app.get("/agents")
def list_agents():
    return {"agents": list(agents.values()), "count": len(agents)}

@app.get("/search")
def search_agents(q: str):
    query = q.lower()
    results = [
        agent for agent in agents.values()
        if query in agent["name"].lower() or query in agent["description"].lower()
    ]
    return {"query": q, "results": results, "count": len(results)}

@app.post("/usage")
def log_usage(log: UsageLog):
    if log.target not in agents:
        raise HTTPException(
            status_code=404,
            detail=f"Target agent '{log.target}' not found. Register it first."
        )
    if log.request_id in seen_request_ids:
        return {
            "message": f"Duplicate request_id '{log.request_id}' ignored.",
            "status": "duplicate"
        }
    seen_request_ids.add(log.request_id)
    usage_log[log.target] += log.units
    return {
        "message": "Usage logged successfully.",
        "caller": log.caller,
        "target": log.target,
        "units": log.units
    }

@app.get("/usage-summary")
def usage_summary():
    if not usage_log:
        return {"message": "No usage recorded yet.", "summary": {}}
    return {
        "summary": dict(usage_log),
        "total_units": sum(usage_log.values())
    }

@app.get("/health")
def health():
    return {"status": "ok", "agents_registered": len(agents)}
