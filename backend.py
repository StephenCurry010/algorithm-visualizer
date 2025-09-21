# backend.py
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import uvicorn

app = FastAPI(title="Graph DFS Backend")

class GraphRequest(BaseModel):
    nodes: List[str]
    edges: List[List[str]]  # directed or undirected pairs [u, v]
    start: Optional[str] = None
    directed: Optional[bool] = False

@app.post("/dfs")
def dfs_endpoint(req: GraphRequest):
    # build adjacency list (preserve insertion order)
    adj = {n: [] for n in req.nodes}
    for u, v in req.edges:
        if u not in adj: adj[u] = []
        if v not in adj: adj[v] = []
        adj[u].append(v)
        if not req.directed:
            adj[v].append(u)

    start = req.start if req.start is not None else (req.nodes[0] if req.nodes else None)
    steps = []  # list of events for frontend to animate

    visited = set()

    def record(event: Dict[str, Any]):
        steps.append(event)

    # iterative DFS using stack to be explicit about operations
    if start is None:
        return {"error": "no start node", "steps": steps}

    stack = [(start, None, False)]  # (node, parent, expanded_flag)
    # expanded_flag False => first time seeing node (enter), True => finishing (exit)
    while stack:
        node, parent, expanded = stack.pop()
        if not expanded:
            if node in visited:
                # already visited -> skip but can record an attempted visit
                record({"type": "skip", "node": node, "from": parent})
                continue
            # entering node
            record({"type": "enter", "node": node, "from": parent, "stack_snapshot": [s[0] for s in stack]})
            visited.add(node)
            # push exit event
            stack.append((node, parent, True))
            # push neighbors in reverse order so first neighbor is processed first (preserve adjacency order)
            neighbors = adj.get(node, [])
            for nb in reversed(neighbors):
                if nb not in visited:
                    stack.append((nb, node, False))
                else:
                    # record that we saw an already visited neighbor (optional)
                    record({"type": "seen_neighbor", "from": node, "to": nb})
        else:
            # exiting node
            record({"type": "exit", "node": node, "from": parent, "stack_snapshot": [s[0] for s in stack]})

    return {"steps": steps, "visit_order": [e["node"] for e in steps if e["type"] == "enter"]}

if __name__ == "__main__":
    # 开发模式运行： uvicorn backend:app --reload
    uvicorn.run("backend:app", host="127.0.0.1", port=8000, reload=True)
