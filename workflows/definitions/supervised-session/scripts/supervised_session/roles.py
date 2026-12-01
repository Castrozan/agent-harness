TIERS = ("small", "medium", "large")

ROLE_OF_NODE = {"plan": "planner", "replan": "replanner", "work_1": "workers"}

ROLE_REACHING_STUBS = {
    "discover": {"has_board": "no", "context_path": ""},
    "pick": {
        "mode": "replan",
        "lane_1": "lane",
        "lane_2": "",
        "lane_3": "",
        "lane_4": "",
        "lane_5": "",
        "replan_path": "",
        "attention": "",
    },
}


def model_bindings_for(minimum_tier: str) -> list[str]:
    if minimum_tier not in TIERS:
        return []
    floor_index = TIERS.index(minimum_tier)
    return [f"{tier}={minimum_tier}" for tier in TIERS[:floor_index]]


def roles_from_trace(trace: list[dict]) -> list[dict]:
    resolutions = {
        entry["nodeId"]: entry["resolution"]
        for entry in trace
        if entry.get("nodeId") in ROLE_OF_NODE
        and isinstance(entry.get("resolution"), dict)
    }
    return [
        {
            "role": role,
            "provider": resolutions[node_id]["provider"],
            "model": resolutions[node_id]["model"],
            "effort": resolutions[node_id]["effort"],
        }
        for node_id, role in ROLE_OF_NODE.items()
        if node_id in resolutions
    ]
