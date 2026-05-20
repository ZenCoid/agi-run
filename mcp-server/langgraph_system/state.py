from typing import TypedDict, Any, Dict

class AgentState(TypedDict):
    reddit: Dict[str, Any]
    arxiv: Dict[str, Any]
    analysis: Dict[str, Any]
    delta: Dict[str, Any]
    planner: Dict[str, Any]
    critic: Dict[str, Any]
    explorer: Dict[str, Any]
    executor: Dict[str, Any]
    memory: Dict[str, Any]