
import re
from urllib.parse import quote_plus
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Punters' Challenge Consensus", page_icon="⚽", layout="centered"
)

st.title("⚽ Punters' Challenge Consensus")
st.caption(
    "Free score consensus: PredictZ, Forebet, WinDrawWin & Vitibet (No Odds)"
)

if "matches" not in st.session_state:
    st.session_state.matches = []

if "weights" not in st.session_state:
    st.session_state.weights = {
        "PredictZ": 1.5,
        "Forebet": 1.5,
        "WinDrawWin": 1.2,
        "Vitibet": 1.0,
        "Other": 1.0,
    }


def get_punters_pick(home_goals, away_goals):
    diff = round(home_goals) - round(away_goals)
    if diff == 0:
        return "Draw"
    elif diff == 1:
        return "Home: Win by 1"
    elif diff == 2:
        return "Home: Win by 2"
    elif diff >= 3:
        return "Home: Win by 3+"
    elif diff == -1:
        return "Away: Win by 1"
    elif diff == -2:
        return "Away: Win by 2"
    else:
        return "Away: Win by 3+"


def parse_single_score(text):
    match = re.search(r"\b(\d+)\s*[-:]\s*(\d+)\b", str(text))
    if match:
        return (int(match.group(1)), int(match.group(2)))
    return None


def parse_all_scores(raw_text):
    pairs = re.findall(r"\b(\d+)\s*[-:]\s*(\d+)\b", str(raw_text))
    return [(int(h), int(a)) for h, a in pairs]


def calculate_weighted_consensus(weighted_scores):
    total_weight = sum(w for _, _, _, w in weighted_scores)
    w_home = sum(h * w for _, h, _, w in weighted_scores) / total_weight
    w_away = sum(a * w for _, _, a, w in weighted_scores) / total_weight

    bucket_weights = {}
    for _, h, a, w in weighted_scores:
        pick = get_punters_pick(h, a)
        bucket_weights[pick] = bucket_weights.get(pick, 0) + w

    best_pick = max(bucket_weights, key=bucket_weights.get)
    confidence = round((bucket_weights[best_pick] / total_weight) * 100)
    avg_pick = get_punters_pick(w_home, w_away)

    return {
        "w_home": w_home,
        "w_away": w_away,
        "best_pick": best_pick,
        "avg_pick": avg_pick,
        "confidence": confidence,
    }


tab1, tab2, tab3, tab4 = st.tabs([
    "➕ Add Match",
    "📋 Pick Sheet",
    "⚡ Bulk Paste",
    "⚖️ Site Weights",
])

with tab1:
    st.subheader("Enter Fixture & Predictions")

    col1, col2 = st.columns(2)
    home_team = col1.text_input("Home Team", placeholder="e.g. CHIEFS")
    away_team = col2.text_input("Away Team", placeholder="e.g. TS GALAXY FC")

    if home_team and away_team:
        st.caption("🔎 Tap a button to search that exact match:")
        b1, b2, b3, b4 = st.columns(4)

        q_pz = quote_plus(f"site:predictz.com {home_team} vs {away_team}")
        q_fb = quote_plus(f"site:forebet.com {home_team} {away_team} prediction")
        q_wdw = quote_plus(f"site:windrawwin.com {home_team} v {away_team}")
        q_vb = quote_plus(f"site:vitibet.com {home_team} {away_team}")

        b1.link_button(
            "PredictZ",
            f"https://google.com/search?q={q_pz}",
            use_container_width=True,
        )
        b2.link_button(
            "Forebet",
            f"https://google.com/search?q={q_fb}",
            use_container_width=True,
        )
        b3.link_button(
            "WinDrawWin",
            f"https://google.com/search?q={q_wdw}",
            use_container_width=True,
        )
        b4.link_button(
            "Vitibet",
            f"https://google.com/search?q={q_vb}",
            use_container_width=True,
        )

    with st.form("match_form", clear_on_submit=True):
        st.markdown("**Predicted Scores (Format: 2-1 or 1:1)**")
        s1, s2 = st.columns(2)
        p_score = s1.text_input(
            f"PredictZ (x{st.session_state.weights['PredictZ']})",
            placeholder="2-0",
        )
        fb_score = s2.text_input(
            f"Forebet (x{st.session_state.weights['Forebet']})",
            placeholder="1-0",
        )

        s3, s4 = st.columns(2)
        wdw_score = s3.text_input(
            f"WinDrawWin (x{st.session_state.weights['WinDrawWin']})",
            placeholder="2-1",
        )
        vb_score = s4.text_input(
            f"Vitibet (x{st.session_state.weights['Vitibet']})",
            placeholder="1-1",
        )

        extra_scores = st.text_input(
            f"Extra Free Sites (x{st.session_state.weights['Other']} each, comma separated)",
            placeholder="e.g. 2-0, 3-1",
        )

        submitted = st.form_submit_button(
            "Add to Pick Sheet", use_container_width=True
        )

        if submitted:
            if not home_team or not away_team:
                st.error("Please enter both Home and Away team names above.")
            else:
                entries = []
                for name, raw in [
                    ("PredictZ", p_score),
                    ("Forebet", fb_score),
                    ("WinDrawWin", wdw_score),
                    ("Vitibet", vb_score),
                ]:
                    parsed = parse_single_score(raw)
                    if parsed:
                        entries.append((
                            name,
                            parsed[0],
                            parsed[1],
                            st.session_state.weights[name],
                        ))

                for h, a in parse_all_scores(extra_scores):
                    entries.append(
                        ("Other", h, a, st.session_state.weights["Other"])
                    )

                if not entries:
                    st.error("Enter at least one valid scoreline like 2-1.")
                else:
                    res = calculate_weighted_consensus(entries)
                    st.session_state.matches.append({
                        "Match": (
                            f"{home_team.strip().upper()} vs"
                            f" {away_team.strip().upper()}"
                        ),
                        "Sources": len(entries),
                        "Scores": ", ".join(
                            [f"{h}-{a} ({n[:2]})" for n, h, a, _ in entries]
                        ),
                        "Weighted Avg": f"{res['w_home']:.1f} - {res['w_away']:.1f}",
                        "Consensus Pick": res["best_pick"],
                        "Avg Margin": res["avg_pick"],
                        "Confidence": f"{res['confidence']}%",
                    })
                    st.success(
                        f"Saved **{home_team.upper()} vs {away_team.upper()}** ➡️ **{res['best_pick']}**"
                    )

with tab2:
    st.subheader("Your Hollywoodbets Pick Sheet")
    if st.session_state.matches:
        df = pd.DataFrame(st.session_state.matches)
        st.dataframe(df, use_container_width=True, hide_index=True)

        st.markdown("### 📱 Copy-Paste Summary")
        summary = "\n".join([
            f"{i+1}. {m['Match']} ➡️ {m['Consensus Pick']} (Avg: {m['Weighted Avg']} | {m['Confidence']})"
            for i, m in enumerate(st.session_state.matches)
        ])
        st.code(summary, language=None)

        col_a, col_b = st.columns(2)
        csv = df.to_csv(index=False).encode("utf-8")
        col_a.download_button(
            "⬇️ Save CSV",
            csv,
            "punters_consensus.csv",
            "text/csv",
            use_container_width=True,
        )
        if col_b.button("🗑️ Clear All", use_container_width=True):
            st.session_state.matches = []
            st.rerun()
    else:
        st.info("Your pick sheet is empty. Add matches in Tab 1 or Tab 3.")

with tab3:
    st.subheader("Bulk Paste Fixtures & Scores")
    st.caption(
        "Paste one match per line. Add scores anywhere on the line after a colon (:)."
    )
    sample = (
        "CHIEFS vs TS GALAXY FC: 2-0, 1-0, 2-1\n"
        "CHIPPA UNITED FC vs AMAZULU: 1-1, 0-1, 1-1\n"
        "DURBAN CITY FC vs MARUMO GALLANTS FC: 1-0, 2-0\n"
        "MAN CITY vs BRADFORD: 3-0, 4-0, 3-1"
    )
    bulk_text = st.text_area("Paste lines here:", value=sample, height=180)

    if st.button("Process All Lines", use_container_width=True):
        added = 0
        for line in bulk_text.strip().splitlines():
            if not line.strip():
                continue
            if ":" in line:
                match_part, scores_part = line.split(":", 1)
            else:
                match_part, scores_part = line, line

            scores = parse_all_scores(scores_part)
            if scores:
                clean_name = re.sub(
                    r"\b\d+\s*[-:]\s*\d+\b", "", match_part
                ).strip(" -:")
                entries = [("Bulk", h, a, 1.0) for h, a in scores]
                res = calculate_weighted_consensus(entries)

                st.session_state.matches.append({
                    "Match": (
                        clean_name.upper()
                        if clean_name
                        else f"Match {len(st.session_state.matches)+1}"
                    ),
                    "Sources": len(scores),
                    "Scores": ", ".join([f"{h}-{a}" for h, a in scores]),
                    "Weighted Avg": f"{res['w_home']:.1f} - {res['w_away']:.1f}",
                    "Consensus Pick": res["best_pick"],
                    "Avg Margin": res["avg_pick"],
                    "Confidence": f"{res['confidence']}%",
                })
                added += 1
        if added:
            st.success(f"Added {added} matches! Open the Pick Sheet tab.")

with tab4:
    st.subheader("Adjust Tipster Trust Weights")
    st.caption(
        "Give higher weight (e.g. 2.0) to sites that perform best for you."
    )

        for site in st.session_state.weights:
        st.session_state.weights[site] = st.slider(
            f"{site} Weight",
            min_value=0.5,
            max_value=3.0,
            value=float(st.session_state.weights[site]),
            step=0.5,
        )
    st.success("Weights update automatically!")

