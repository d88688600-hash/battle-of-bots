import streamlit as st
import requests
import os
import time
import html
import pandas as pd
from typing import List

# -----------------------------
# Battle of the Bots — Game Booth Edition
# -----------------------------
st.set_page_config(page_title="🎮 Battle of the Bots — Game Booth", layout="wide")

OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY") or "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"

# -----------------------------
# Styles — Game Booth Look
# -----------------------------
st.markdown(
    """
    <style>
    .page-title { font-size:38px; font-weight:800; text-align:center; margin-bottom:10px; }
    .subtitle { text-align:center; font-size:18px; color:#f5f5f5; margin-bottom:20px; }
    .card { padding:18px; border-radius:14px; background:#fff; color:#000; box-shadow:0 8px 25px rgba(0,0,0,0.15); margin-bottom:16px; }
    .player-card { background:#fff9e6; }
    .ai-card { background:#e6f7ff; }
    .winner { background:#fffae6; border-left:6px solid #222; padding:12px; border-radius:8px; color:#000; font-size:18px; font-weight:600; }
    pre { color:#000; white-space:pre-wrap; word-wrap:break-word; }
    .score-box { font-size:26px; font-weight:700; text-align:center; margin:8px 0; }
    </style>
    """,
    unsafe_allow_html=True,
)

# -----------------------------
# Utilities
# -----------------------------
def safe_html(text: str) -> str:
    return html.escape(text)


def call_openrouter(prompt: str, role: str = "assistant", model: str = "openai/gpt-4o-mini", temperature: float = 0.7, max_tokens: int = 600) -> str:
    if not OPENROUTER_API_KEY:
        return "ERROR: No API key available"
    try:
        r = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={"Authorization": f"Bearer {OPENROUTER_API_KEY}", "Content-Type": "application/json"},
            json={
                "model": model,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "messages": [
                    {"role": "system", "content": f"You are a helpful {role}."},
                    {"role": "user", "content": prompt},
                ],
            },
            timeout=20,
        )
        r.raise_for_status()
        data = r.json()
        return data["choices"][0]["message"]["content"].strip()
    except Exception as e:
        return f"ERROR: {str(e)}"


# Local judge fallback
def compute_local_scores(task: str, human_responses: List[str], ai_response: str):
    names = [f"Player {i+1}" for i in range(len(human_responses))] + ["AI Agent"]
    responses = human_responses + [ai_response]
    rows = []
    for name, text in zip(names, responses):
        words = len(text.split())
        score = min(10, max(1, words // 5))
        comment = "Detailed." if words > 20 else "Too short."
        rows.append({"Name": name, "Score": score, "Comments": comment})
    df = pd.DataFrame(rows)
    winner = df.loc[df['Score'].idxmax()]
    verdict = "\n".join([f"{r['Name']}: {r['Score']}/10 — {r['Comments']}" for _, r in df.iterrows()])
    verdict += f"\n\nWinner: {winner['Name']} ({winner['Score']}/10)"
    return df, verdict

# -----------------------------
# Header
# -----------------------------
st.markdown("<div class='page-title'>🎮 Battle of the Bots — Game Booth</div>", unsafe_allow_html=True)
st.markdown("<div class='subtitle'>Bring any topic. Humans vs AI. Fun, fast rounds. Attract the crowd!</div>", unsafe_allow_html=True)

st.image("https://images.unsplash.com/photo-1606813903171-bf8b46d0f0f7?auto=format&fit=crop&w=1600&q=80", use_column_width=True)

st.markdown("---")

# -----------------------------
# Sidebar Controls
# -----------------------------
with st.sidebar:
    st.header("Controls 🎛️")
    model = st.selectbox("AI Model", [
        "openai/gpt-4o-mini",   # ✅ cheapest & best for booth
        "mistralai/mistral-7b-instruct",
        "openai/gpt-3.5-turbo"
    ], index=0)
    judge_mode = st.radio("Judge Mode", ["AI Judge", "Local Judge"], index=0)
    num_players = st.radio("Number of Players", [1, 2, 3, 4], index=1)
    temperature = st.slider("AI Creativity (Temperature)", 0.0, 1.0, 0.7, step=0.05)
    max_tokens = st.slider("Max Tokens", 100, 1500, 500, step=50)
    show_history = st.checkbox("Show Round History", True)

# -----------------------------
# Input Form
# -----------------------------
with st.form("battle_form"):
    task = st.text_input("🎯 Challenge Task", "Tell about Bengaluru")
    player_responses = []
    for i in range(num_players):
        player_responses.append(st.text_area(f"Player {i+1} Response", height=120, key=f"p{i}"))
    submitted = st.form_submit_button("⚔️ Start Battle Round")

if "rounds" not in st.session_state:
    st.session_state.rounds = []

# -----------------------------
# Battle Execution
# -----------------------------
if submitted:
    if any(r.strip() == "" for r in player_responses):
        st.error("All players must enter a response.")
    else:
        with st.spinner("🤖 AI is preparing its response..."):
            if judge_mode == "AI Judge":
                ai_response = call_openrouter(f"Task: {task}\nProvide a clear structured answer.", role="creative strategist", model=model, temperature=temperature, max_tokens=max_tokens)
                if ai_response.startswith("ERROR"):
                    ai_response = f"(Fallback AI) Headline: {task}\n- Point 1\n- Point 2\n- Point 3"
            else:
                ai_response = f"(Local AI) Headline: {task}\n- Point 1\n- Point 2\n- Point 3"

        if judge_mode == "AI Judge":
            judge_prompt = f"TASK: {task}\n\nRESPONSES:\n"
            for idx, r in enumerate(player_responses):
                judge_prompt += f"Player {idx+1}: {r}\n"
            judge_prompt += f"AI Agent: {ai_response}\n\nJudge all with scores out of 10 and declare a winner."
            verdict = call_openrouter(judge_prompt, role="competition judge", model=model, temperature=0.2, max_tokens=500)
            if verdict.startswith("ERROR"):
                scores_df, verdict = compute_local_scores(task, player_responses, ai_response)
            else:
                scores_df = None
        else:
            scores_df, verdict = compute_local_scores(task, player_responses, ai_response)

        st.markdown("---")
        cols = st.columns(num_players + 1)
        for i in range(num_players):
            cols[i].markdown(f"<div class='card player-card'><b>Player {i+1}</b><br><pre>{safe_html(player_responses[i])}</pre></div>", unsafe_allow_html=True)
        cols[-1].markdown(f"<div class='card ai-card'><b>🤖 AI Agent</b><br><pre>{safe_html(ai_response)}</pre></div>", unsafe_allow_html=True)

        st.markdown("---")
        st.subheader("🏆 Verdict")
        st.markdown(f"<div class='winner'>{safe_html(verdict)}</div>", unsafe_allow_html=True)

        if scores_df is not None:
            st.markdown("### Parsed Scores")
            st.dataframe(scores_df)

        st.balloons()

        st.session_state.rounds.insert(0, {"task": task, "players": player_responses, "ai": ai_response, "verdict": verdict, "time": time.time()})

# -----------------------------
# History
# -----------------------------
if show_history:
    st.sidebar.markdown("---")
    st.sidebar.subheader("Recent Rounds")
    for r in st.session_state.rounds[:5]:
        st.sidebar.markdown(f"**{r['task']}** — {pd.to_datetime(r['time'], unit='s')}")
        st.sidebar.markdown(f"<pre>{safe_html(r['verdict'][:200])}</pre>", unsafe_allow_html=True)
        st.sidebar.markdown("---")
