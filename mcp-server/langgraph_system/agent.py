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

def semantic_score(tokens, keywords):
    return sum(1 for t in tokens for k in keywords if k in t)


# =========================
# 🧠 EMBEDDINGS ENGINE
# =========================
def embed_texts(texts):
    if not EMBEDDINGS_ENABLED:
        return None
    return EMBED_MODEL.encode(texts)


def cluster_embeddings(embeddings, threshold=0.55):
    clusters = []

    for i, vec in enumerate(embeddings):
        placed = False

        for c in clusters:
            sim = np.dot(vec, c["center"]) / (
                np.linalg.norm(vec) * np.linalg.norm(c["center"]) + 1e-9
            )

            if sim > threshold:
                c["items"].append(i)
                c["vectors"].append(vec)
                c["center"] = np.mean(c["vectors"], axis=0)
                placed = True
                break

        if not placed:
            clusters.append({
                "items": [i],
                "vectors": [vec],
                "center": vec
            })

    return clusters


# =========================
# 🧠 ANALYSIS ENGINE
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

    embedding_info = {"enabled": EMBEDDINGS_ENABLED}

    if EMBEDDINGS_ENABLED:
        vectors = embed_texts(all_texts)
        clusters = cluster_embeddings(vectors)
        embedding_info.update({
            "trend": f"cluster_{len(clusters)}",
            "clusters": {
                "count": len(clusters),
                "largest": max(len(c["items"]) for c in clusters)
            }
        })

    legacy_trend = "ai_agents" if "ai" in top_keywords else "unknown"

    reasoning = {
        "why_trend": f"dominant cluster = {dominant_trend}",
        "keyword_support": top_keywords[:5],
        "embedding_support": embedding_info.get("trend", "disabled")
    }

    forecast = {
        "next_trend": dominant_trend,
        "confidence": min(0.9, cluster_scores[dominant_trend] / (sum(cluster_scores.values()) + 1))
    }

    contradiction = (
        "true" if (legacy_trend != dominant_trend and legacy_trend != "unknown")
        else "none"
    )

    return {
        "keywords": top_keywords[:5],
        "clusters": cluster_scores,
        "dominant_trend": dominant_trend,
        "trend": legacy_trend,
        "embedding": embedding_info,
        "reasoning": reasoning,
        "forecast": forecast,
        "contradiction": contradiction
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


# =========================
# 🧠 MEMORY REFLECTION
# =========================
def memory_reflection_analysis():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT trend FROM runs ORDER BY id DESC LIMIT 30")
    rows = cur.fetchall()
    conn.close()

    trends = [r[0] for r in rows]

    if len(trends) < 3:
        return {"status": "insufficient_data", "stability_score": 0, "uncertainty": 0}

    freq = {}
    for t in trends:
        freq[t] = freq.get(t, 0) + 1

    stability_score = max(freq.values()) / len(trends)
    uncertainty = 1 - sum((v / len(trends)) ** 2 for v in freq.values())

    return {
        "dominant_memory_trend": max(freq, key=freq.get),
        "stability_score": round(stability_score, 3),
        "uncertainty": round(uncertainty, 3),
        "memory_depth": len(trends)
    }


# =========================
# 🧠 COGNITIVE LOOP V2
# =========================

def planner_v2(analysis, reflection, delta_result):
    uncertainty = reflection.get("uncertainty", 0.5)
    stability = reflection.get("stability_score", 0.5)
    trend = analysis["trend"]

    if delta_result["mode"] == "shift_detected":
        goal = "stabilize understanding of new trend shift"
    elif uncertainty > 0.6:
        goal = "explore ambiguous signals"
    elif stability < 0.4:
        goal = "reduce noise"
    else:
        goal = f"focus on {trend}"

    return {"goal": goal, "uncertainty": uncertainty, "stability": stability}


def critic_v2(analysis, reflection, delta_result):
    risk = 0

    if analysis.get("contradiction") == "true":
        risk += 0.4

    risk += reflection.get("uncertainty", 0.5) * 0.3

    if delta_result["mode"] == "shift_detected":
        risk += 0.2

    level = "high" if risk > 0.6 else "medium" if risk > 0.3 else "low"

    return {
        "risk_score": round(risk, 3),
        "risk_level": level,
        "confidence": round(1 - risk, 3)
    }


def explorer_v2(analysis, reflection):
    clusters = analysis.get("clusters", {})
    top = max(clusters, key=clusters.get)

    h = []

    if reflection.get("uncertainty", 0) > 0.6:
        h.append("data_noise_present")

    if top == "ai":
        h.append("ai_acceleration_detected")

    if not h:
        h.append("stable_state")

    return {"hypotheses": h, "primary_signal": top}


def executor_v2(planner, critic):
    if critic["risk_level"] == "high":
        decision = "analyze_more_before_action"
    elif "shift" in planner["goal"]:
        decision = "explore_new_pattern"
    elif critic["risk_level"] == "medium":
        decision = "balanced_mode"
    else:
        decision = "exploit_trend"

    return {"decision": decision}


# =========================
# 🤖 AUTONOMOUS LOOP
# =========================

def autonomous_loop(interval=15):
    print("=== AUTONOMOUS AGENT LOOP STARTED ===\n")

    while True:
        reddit = call_tool("reddit_fetch", {})
        arxiv = call_tool("arxiv_search", {"query": "ai", "max_results": 5})

        analysis = analyze(reddit, arxiv)
        delta_result = delta(analysis["trend"])
        save_run(reddit, arxiv, analysis, delta_result)

        reflection = memory_reflection_analysis()

        planner = planner_v2(analysis, reflection, delta_result)
        critic = critic_v2(analysis, reflection, delta_result)
        explorer = explorer_v2(analysis, reflection)
        executor = executor_v2(planner, critic)

        print("\n================ LOOP CYCLE ================\n")
        print(json.dumps({
            "analysis": analysis,
            "delta": delta_result,
            "reflection": reflection,
            "planner": planner,
            "critic": critic,
            "explorer": explorer,
            "executor": executor
        }, indent=2))

        print("\n💡 LOOP INSIGHT:")
        print("Trend:", analysis["trend"])
        print("Decision:", executor["decision"])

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
        print("\n💡 FINAL:", analysis["trend"], "|", delta_result["insight"])

    elif cmd == "loop":
        autonomous_loop()

    elif cmd == "memory":
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("SELECT * FROM runs ORDER BY id DESC LIMIT 10")
        print(json.dumps(cur.fetchall(), indent=2))
        conn.close()