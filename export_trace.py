"""Exporta el JSON de loop.py como JSONL sin entradas ni respuestas."""
from datetime import datetime, timezone
import json
import sys
from uuid import uuid4


def rows(state):
    root = uuid4().hex
    role = "orchestrator"
    for i, e in enumerate(state["eventos"], 1):
        phase = e["fase"]
        if phase == "consulta":
            role = "worker" if e["rol"] == "worker" else "orchestrator"
        elif phase == "evaluar":
            role = "evaluator"
        elif phase == "detener":
            role = "orchestrator"
        attempt = e["vuelta"]
        child = role != "orchestrator"
        tokens = e.get("tokens", 0)
        failed = bool(e.get("fallos")) or (phase == "detener" and state["fin"] != "aceptado")
        yield dict(event_id=f"{root}-{i}", task_id=f"{root}-{role}" if child else root,
                   parent_task_id=root if child else None, role=role,
                   model="simulated-" + role, attempt=attempt, event=phase,
                   input_tokens=tokens // 2, output_tokens=tokens - tokens // 2,
                   status="failed" if failed else "success",
                   estimated_cost_usd=e.get("micro_usd", 0) / 1_000_000,
                   timestamp=datetime.now(timezone.utc).isoformat(), simulated=True,
                   reason=e.get("motivo"))


if __name__ == "__main__":
    for row in rows(json.load(sys.stdin)):
        print(json.dumps(row))
