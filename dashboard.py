#!/usr/bin/env python3
"""
forex_crv_scanner – Streamlit Dashboard
========================================
Start:  streamlit run dashboard.py
"""

import os, sys, json, traceback
sys.dont_write_bytecode = True

import streamlit as st
import pandas as pd
from datetime import datetime
import json, os, traceback


@st.cache_data(ttl=300, show_spinner=False)
def run_cached():
    """Gecachter Scan – 5 Minuten gültig (verhindert Timeouts)."""
    from app.runner import run
    return run(verbose=False)


def load_cached_data():
    """Lädt zuletzt gespeicherte Daten aus JSON (für schnellen Start)."""
    try:
        with open("data/ranked/ranked_pairs.json", "r") as f:
            data = json.load(f)
        if data:
            from app.models import RankedPair
            return [RankedPair(**d) for d in data]
    except Exception:
        pass
    return None

st.set_page_config(page_title="Forex CRV Scanner", layout="wide")
st.title("📊 Forex CRV Scanner")
st.caption(f"{datetime.now().strftime('%d.%m.%Y %H:%M')} UTC · 10 Datenquellen · 12 Währungspaare")

# Sidebar
with st.sidebar:
    st.header("Steuerung")
    if st.button("🔄 Jetzt scannen", type="primary", use_container_width=True):
        with st.spinner("Sammle 212 Signale von 10 Quellen (dauert ~2 Min.)..."):
            try:
                ranked = run_cached.clear()
                ranked = run_cached()
                st.session_state["ranked"] = ranked
                st.session_state["timestamp"] = datetime.now()
                st.success(f"Fertig! {len(ranked)} Pairs gerankt.")
            except Exception as e:
                st.error(f"Scan-Fehler: {e}")
                st.code(traceback.format_exc())
        st.rerun()

    st.divider()
    st.markdown("**Datenquellen**")
    for q in [
        "Investing.com (Technische Indikatoren)",
        "FXStreet (Forecast Sentiment)",
        "ActionForex (Pivot Points)",
        "FXSSI (Retail Sentiment)",
        "LiteFinance (Live Rates)",
        "DailyFX (MACD + Trend)",
        "ForexCrunch (Bollinger Bands)",
        "WalletInvestor (AI Forecast)",
        "RoboForex (Trade Ideas)",
        "DailyForex (RSI/Stochastic)",
    ]:
        st.markdown(f"- {q}")

# Initial: gecachte Daten oder gespeicherte JSON-Daten laden
if "ranked" not in st.session_state:
    cached = load_cached_data()
    if cached:
        st.session_state["ranked"] = cached
        st.session_state["timestamp"] = datetime.now()

if "ranked" in st.session_state and st.session_state["ranked"]:
    ranked = st.session_state["ranked"]
    ts = st.session_state.get("timestamp", datetime.now())

    st.subheader(f"🏆 Ranking · {len(ranked)} Pairs")
    st.caption(f"Stand: {ts.strftime('%d.%m.%Y %H:%M:%S')}")

    rows = []
    for i, r in enumerate(ranked, 1):
        arrow = "🟢" if r.direction == "long" else "🔴"
        rows.append({
            "Rang": i,
            "Pair": r.pair,
            "": arrow,
            "Richtung": r.direction.upper(),
            "Spot": f"{r.spot:.4f}" if r.spot else "-",
            "Target": f"{r.target:.4f}",
            "Stop": f"{r.stop:.4f}",
            "CRV": f"{r.crv:.1f}",
            "Score": f"{r.final_score:.3f}",
            "Quellen": ", ".join(r.sources_used),
        })

    df = pd.DataFrame(rows)
    st.dataframe(df, hide_index=True, use_container_width=True,
                 column_config={"": st.column_config.TextColumn(width="small")})

    with st.expander("📋 Detailansicht pro Pair"):
        col1, col2 = st.columns(2)
        for idx, r in enumerate(ranked):
            col = col1 if idx % 2 == 0 else col2
            arrow = "🟢" if r.direction == "long" else "🔴"
            with col:
                st.markdown(f"**{r.pair}** {arrow} Score **{r.final_score:.3f}**")
                st.markdown(f"Richtung: {r.direction.upper()} | CRV: {r.crv:.1f}")
                st.markdown(f"Spot: {r.spot:.4f} → Target: {r.target:.4f} (Stop: {r.stop:.4f})")
                st.markdown(f"Quellen: {', '.join(r.sources_used)}")
                st.divider()

    col_a, col_b = st.columns(2)
    with col_a:
        st.download_button("📥 Ranking als JSON",
                           json.dumps([r.to_dict() for r in ranked], indent=2),
                           "ranked_pairs.json", use_container_width=True)
    with col_b:
        if os.path.exists("data/normalized/signals.json"):
            with open("data/normalized/signals.json", "r") as f:
                st.download_button("📥 Alle Signale", f.read(), "signals.json",
                                   use_container_width=True)
else:
    st.info("👈 Klicke auf **Jetzt scannen** um das erste Ranking zu erstellen.")
    st.markdown("""
    ### Live-Demo
    Der Scanner aggregiert **212 Signale** aus **10 Quellen** für **12 Forex-Paare**:

    | Quelle | Typ |
    |---|---|
    | Investing.com | Technische Indikatoren |
    | FXStreet | Forecast Sentiment |
    | ActionForex | Pivot Points |
    | FXSSI | Retail Sentiment (Contrarian) |
    | LiteFinance | Live Kursdaten |
    | DailyFX | MACD + Trend Momentum |
    | ForexCrunch | Bollinger Bands + ATR |
    | WalletInvestor | KI-Forecast 7d-5y |
    | RoboForex | Trade Ideas Entry/Stop/Target |
    | DailyForex | RSI + Stochastic |
    """)

st.divider()
st.caption("forex_crv_scanner · MVP · 10 Quellen · 212 Signale · 12 Pairs")
