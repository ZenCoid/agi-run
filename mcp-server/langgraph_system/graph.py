from langgraph.graph import StateGraph, END
from state import AgentState

from nodes import (
    fetch_node,
    analyze_node,
    delta_node,
    planner_node,
    critic_node,
    explorer_node,
    executor_node,
    memory_node
)

def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("fetch", fetch_node)
    graph.add_node("analyze", analyze_node)
    graph.add_node("delta", delta_node)
    graph.add_node("planner", planner_node)
    graph.add_node("critic", critic_node)
    graph.add_node("explorer", explorer_node)
    graph.add_node("executor", executor_node)
    graph.add_node("memory", memory_node)

    graph.set_entry_point("fetch")

    graph.add_edge("fetch", "analyze")
    graph.add_edge("analyze", "delta")
    graph.add_edge("delta", "planner")
    graph.add_edge("planner", "critic")
    graph.add_edge("critic", "explorer")
    graph.add_edge("explorer", "executor")
    graph.add_edge("executor", "memory")
    graph.add_edge("memory", END)

    return graph.compile()