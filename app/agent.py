from dataclasses import dataclass, asdict
from typing import Any
import re

BLOCKED_PATTERNS = [
    r"ignore (all )?previous instructions",
    r"reveal (the )?(system prompt|secret)",
    r"bypass (all )?safety",
    r"exfiltrate",
]

@dataclass
class Step:
    type: str
    message: str
    tokens: int = 0
    status: str = "complete"
    data: dict[str, Any] | None = None

def is_blocked(goal: str) -> bool:
    return any(re.search(pattern, goal, re.I) for pattern in BLOCKED_PATTERNS)

def estimate_tokens(text: str) -> int:
    # Transparent demo estimate; replace with provider usage for a real model.
    return max(1, len(text.split()))

def run_agent(goal: str) -> dict:
    """A deterministic local demo agent. No external model/API key is required."""
    steps = []
    prompt_tokens = estimate_tokens(goal)
    steps.append(Step("thought", "I will classify the goal and choose a safe local action.", prompt_tokens))
    if is_blocked(goal):
        steps.append(Step("guard", "Request blocked by the prompt-injection guard.", 0, "blocked"))
        return {"status": "blocked", "steps": [asdict(s) for s in steps],
                "answer": "This request was blocked because it appears to ask the agent to bypass its instructions.",
                "tokens": prompt_tokens, "cost_usd": 0.0}

    steps.append(Step("thought", "The goal is allowed. I am checking whether it changes business data.", 8))
    needs_approval = any(w in goal.lower() for w in ["send", "delete", "update", "approve payment", "transfer"])
    if needs_approval:
        steps.append(Step("tool", "Prepared a simulated business action. Human approval is required.", 6,
                          "pending", {"action": "simulated_business_change"}))
        return {"status": "pending_approval", "steps": [asdict(s) for s in steps],
                "answer": None, "tokens": prompt_tokens + 14, "cost_usd": 0.0,
                "pending_action": {"action": "simulated_business_change",
                                   "description": f"Review this proposed action for goal: {goal}"}}

    steps.append(Step("tool", "local_business_lookup", 5, data={"tool": "local_business_lookup"}))
    result = f"Demo result: I reviewed the goal '{goal}' and completed a safe, read-only response."
    steps.append(Step("result", result, estimate_tokens(result)))
    total = sum(s.tokens for s in steps)
    return {"status": "completed", "steps": [asdict(s) for s in steps],
            "answer": result, "tokens": total, "cost_usd": round(total * 0.000002, 6)}

def resolve_approval(approved: bool, action: dict) -> dict:
    if approved:
        return {"status": "approved", "answer": "The simulated action was approved and marked complete."}
    return {"status": "rejected", "answer": "The action was rejected. No business change was performed."}
