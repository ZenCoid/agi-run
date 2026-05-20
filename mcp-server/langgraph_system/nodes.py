from tools import call_tool
from collections import Counter
from memory import save_memory


# =========================
# FETCH NODE
# =========================
def fetch_node(state):
    reddit = call_tool("reddit_fetch", {})
    arxiv = call_tool("arxiv_search", {"query": "ai", "max_results": 5})

    return {
        **state,
        "reddit": reddit,
        "arxiv": arxiv
    }


# =========================
# ANALYZE NODE
# =========================
def analyze_node(state):
    text = " ".join(
        [p["title"] for p in state["reddit"].get("data", [])] +
        [p["title"] for p in state["arxiv"].get("data", [])]
    ).lower()

    words = text.split()
    freq = Counter(words)

    top = freq.most_common(5)

    return {
        **state,
        "analysis": {
            "keywords": [w for w, _ in top],
            "dominant_trend": top[0][0] if top else "unknown",
            "trend": "ai_agents" if "ai" in words else "unknown"
        }
    }


# =========================
# DELTA NODE
# =========================
def delta_node(state):
    old = state.get("memory", {}).get("trend", "unknown")
    new = state["analysis"]["trend"]

    if old == new:
        mode = "stable"
    else:
        mode = "shift"

    return {
        **state,
        "delta": {
            "mode": mode,
            "old": old,
            "new": new
        }
    }


# =========================
# PLANNER NODE
# =========================
def planner_node(state):
    return {
        **state,
        "planner": {
            "goal": f"focus on {state['analysis']['dominant_trend']}"
        }
    }


# =========================
# CRITIC NODE
# =========================
def critic_node(state):
    risk = "low" if state["analysis"]["trend"] != "unknown" else "high"

    return {
        **state,
        "critic": {"risk": risk}
    }


# =========================
# EXPLORER NODE
# =========================
def explorer_node(state):
    return {
        **state,
        "explorer": {
            "hypotheses": [
                "trend expansion",
                "noise influence",
                "research spike"
            ]
        }
    }


# =========================
# EXECUTOR NODE
# =========================
def executor_node(state):
    risk = state["critic"]["risk"]

    decision = "exploit" if risk == "low" else "explore"

    return {
        **state,
        "executor": {
            "decision": decision
        }
    }


# =========================
# MEMORY NODE
# =========================
def memory_node(state):
    save_memory(state)

    return state