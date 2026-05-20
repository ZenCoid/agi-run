import sqlite3
import json
import requests
from datetime import datetime, timezone
import math
from collections import Counter
from statistics import mean
import time

# =========================
# 🧠 EMBEDDINGS (UNCHANGED)
# =========================
try:
    from sentence_transformers import SentenceTransformer
    import numpy as np
    EMBED_MODEL = SentenceTransformer("all-MiniLM-L6-v2")
    EMBEDDINGS_ENABLED = True
except Exception:
    EMBEDDINGS_ENABLED = False


DB_PATH = "memory.db"


# =========================
# 🧠 DATABASE SETUP
# =========================
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS runs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        reddit TEXT,
        arxiv TEXT,
        analysis TEXT,
        trend TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS memory_state (
        key TEXT PRIMARY KEY,
        value TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS goals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        goal TEXT,
        priority INTEGER,
        status TEXT,
        created_at TEXT
    )
    """)

    conn.commit()
    conn.close()


# =========================
# 🧠 MEMORY HELPERS
# =========================
def set_state(key, value):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("""
    INSERT INTO memory_state(key, value)
    VALUES (?, ?)
    ON CONFLICT(key) DO UPDATE SET value=excluded.value
    """, (key, json.dumps(value)))

    conn.commit()
    conn.close()


def get_state(key, default=None):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("SELECT value FROM memory_state WHERE key=?", (key,))
    row = cur.fetchone()

    conn.close()

    if not row:
        return default
    return json.loads(row[0])


# =========================
# 🌐 TOOL CALLS
# =========================
BASE_URL = "http://127.0.0.1:8000"

def call_tool(name, input_data):
    try:
        r = requests.post(
            f"{BASE_URL}/call",
            json={"tool": name, "input": input_data},
            timeout=10
        )
        return r.json()
    except Exception as e:
        return {"error": str(e)}


# =========================
# 🧠 TEXT PROCESSING
# =========================
STOPWORDS = {
    "the", "a", "an", "and", "is", "to", "of", "in", "for", "on",
    "it", "this", "that", "are", "was", "with", "as", "at", "by",
    "be", "from", "or", "we", "you", "i"
}

def clean_tokens(text):
    return [
        w.strip(".,!?()[]{}\"'").lower()
        for w in text.split()
        if w.lower() not in STOPWORDS and len(w) > 2
    ]


# =========================
# 🔥 SEMANTIC MAP
# =========================
SEMANTIC_MAP = {
    "ai": ["ai", "gpt", "model", "llm", "machine"],
    "agents": ["agent", "autonomous", "automation", "workflow"],
    "ethics": ["ethic", "safety", "alignment", "responsibility"],
    "research": ["paper", "study", "arxiv"],
    "industry": ["google", "openai", "microsoft", "meta"]
}


# =========================
# 🧠 ANALYSIS ENGINE (UNCHANGED CORE)
# =========================
def analyze(reddit, arxiv):

    reddit_titles = [p["title"].lower() for p in reddit.get("data", [])]
    arxiv_titles = [p["title"].lower() for p in arxiv.get("data", [])]

    all_texts = reddit_titles + arxiv_titles

    tokens = []
    for t in all_texts:
        tokens.extend(clean_tokens(t))

    counts = Counter(tokens)
    top_keywords = [w for w, _ in counts.most_common(10)]

    cluster_scores = {
        k: sum(1 for t in tokens for w in v if w in t)
        for k, v in SEMANTIC_MAP.items()
    }

    dominant_trend = max(cluster_scores, key=cluster_scores.get)

    legacy_trend = "ai_agents" if "ai" in top_keywords else "unknown"

    embedding_info = {"enabled": EMBEDDINGS_ENABLED}

    if EMBEDDINGS_ENABLED:
        vectors = EMBED_MODEL.encode(all_texts)
        embedding_info["trend"] = "vector_space_active"

    return {
        "keywords": top_keywords[:5],
        "clusters": cluster_scores,
        "dominant_trend": dominant_trend,
        "trend": legacy_trend,
        "embedding": embedding_info
    }


# =========================
# 🔁 DELTA ENGINE
# =========================
def delta(new_trend):
    old = get_state("working_trend", "unknown")

    if old == "unknown":
        return {"mode": "initial_run", "insight": "baseline established"}
    elif old == new_trend:
        return {"mode": "stable", "insight": "no major shift detected"}
    else:
        return {
            "mode": "shift_detected",
            "insight": f"trend shift: {old} → {new_trend}"
        }


# =========================
# 🧠 MEMORY SAVE
# =========================
def save_run(reddit, arxiv, analysis, delta_result):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("""
    INSERT INTO runs(timestamp, reddit, arxiv, analysis, trend)
    VALUES (?, ?, ?, ?, ?)
    """, (
        datetime.now(timezone.utc).isoformat(),
        json.dumps(reddit),
        json.dumps(arxiv),
        json.dumps(analysis),
        analysis["trend"]
    ))

    conn.commit()
    conn.close()

    set_state("working_trend", analysis["trend"])


# ============================================================
# 🧠 V10 MULTI-AGENT COGNITIVE LAYER
# ============================================================

def planner_agent(analysis):
    return {
        "intent": "maximize trend alignment",
        "action": f"focus on {analysis['dominant_trend']}"
    }


def critic_agent(analysis):
    issues = []

    if analysis["clusters"]["ai"] < 2:
        issues.append("weak AI signal")

    if analysis["dominant_trend"] == "industry":
        issues.append("over-reliance on industry noise")

    return {
        "issues": issues if issues else ["no major issues"],
        "risk_level": "low" if not issues else "medium"
    }


def explorer_agent(analysis):
    return {
        "hypotheses": [
            "trend may shift toward agents",
            "hidden research spike possible",
            "industry noise influencing signal"
        ]
    }


def executor_agent(planner, critic, explorer):
    confidence = 1.0

    if critic["risk_level"] == "medium":
        confidence -= 0.3

    if len(explorer["hypotheses"]) > 2:
        confidence -= 0.1

    decision = "explore" if confidence < 0.7 else "exploit"

    return {
        "decision": decision,
        "confidence": round(confidence, 2)
    }


def cognitive_fusion(analysis):
    planner = planner_agent(analysis)
    critic = critic_agent(analysis)
    explorer = explorer_agent(analysis)
    executor = executor_agent(planner, critic, explorer)

    return {
        "planner": planner,
        "critic": critic,
        "explorer": explorer,
        "executor": executor
    }


# =========================
# 🤖 AUTONOMOUS LOOP V10
# =========================
def autonomous_loop(interval=15):
    print("=== V10 MULTI-AGENT COGNITIVE LOOP STARTED ===\n")

    while True:
        reddit = call_tool("reddit_fetch", {})
        arxiv = call_tool("arxiv_search", {"query": "ai", "max_results": 5})

        analysis = analyze(reddit, arxiv)
        delta_result = delta(analysis["trend"])

        save_run(reddit, arxiv, analysis, delta_result)

        brain = cognitive_fusion(analysis)

        print("\n================ V10 CYCLE ================\n")
        print(json.dumps({
            "analysis": analysis,
            "delta": delta_result,
            "cognitive_brain": brain
        }, indent=2))

        print("\n💡 V10 DECISION:")
        print("Planner:", brain["planner"]["action"])
        print("Critic Risk:", brain["critic"]["risk_level"])
        print("Decision:", brain["executor"]["decision"])

        time.sleep(interval)


# =========================
# 🧭 CLI
# =========================
if __name__ == "__main__":
    import sys

    init_db()

    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"

    if cmd == "run":
        reddit = call_tool("reddit_fetch", {})
        arxiv = call_tool("arxiv_search", {"query": "ai", "max_results": 5})

        analysis = analyze(reddit, arxiv)
        delta_result = delta(analysis["trend"])

        save_run(reddit, arxiv, analysis, delta_result)

        print(json.dumps(analysis, indent=2))
        print(json.dumps(delta_result, indent=2))

    elif cmd == "loop":
        autonomous_loop()

    elif cmd == "memory":
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("SELECT * FROM runs ORDER BY id DESC LIMIT 10")
        print(json.dumps(cur.fetchall(), indent=2))
        conn.close()