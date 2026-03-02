import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime

st.set_page_config(page_title="CoteStruct Pro", layout="wide", page_icon="📈")
st.title("📈 CoteStruct Pro")
st.markdown("**Lecture Avancée des Cotes • Détection d'Inefficiences Mid-Range (2.15–2.74)**")

with st.sidebar:
    st.header("⚙️ Paramètres")
    leagues = st.multiselect("Ligues", ['EPL', 'LaLiga', 'SerieA', 'Bundesliga'], default=['EPL', 'Bundesliga'])
    odd_min = st.slider("Cote min mid-range", 2.0, 2.5, 2.15)
    odd_max = st.slider("Cote max mid-range", 2.5, 3.5, 2.74)
    run_btn = st.button("🚀 Lancer l'analyse", type="primary")

@st.cache_data(ttl=3600)
def load_data(leagues):
    seasons = ['1920','2021','2122','2223','2324']
    codes = {'EPL':'E0', 'LaLiga':'SP1', 'SerieA':'I1', 'Bundesliga':'D1'}
    dfs = []
    for lig in leagues:
        for s in seasons:
            url = f"https://www.football-data.co.uk/mmz4281/{s}/{codes.get(lig)}.csv"
            try:
                df = pd.read_csv(url, usecols=['Date','HomeTeam','AwayTeam','FTHG','FTAG','B365H','B365D','B365A'])
                df['League'] = lig
                dfs.append(df)
            except:
                pass
    return pd.concat(dfs, ignore_index=True).dropna(subset=['B365H','B365D','B365A','FTHG','FTAG'])

if run_btn:
    with st.spinner("Téléchargement + analyse en cours..."):
        df = load_data(leagues)
        
        inv = 1/df['B365H'] + 1/df['B365D'] + 1/df['B365A']
        df['PmH'] = (1/df['B365H'])/inv
        df['PmD'] = (1/df['B365D'])/inv
        df['PmA'] = (1/df['B365A'])/inv
        
        df['Range_A'] = df['B365A'].apply(lambda x: 'mid_critical' if odd_min <= x <= odd_max else 'other')
        mid_away = df[df['Range_A'] == 'mid_critical'].copy()
        
        actual_p = (mid_away['FTAG'] > mid_away['FTHG']).mean()
        market_p = mid_away['PmA'].mean()
        edge = (actual_p - market_p) * 100
        
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Matchs mid-away", len(mid_away))
        col2.metric("Edge réel", f"+{edge:.1f} pp")
        col3.metric("Probabilité réelle", f"{actual_p:.1%}")
        col4.metric("Probabilité marché", f"{market_p:.1%}")
        
        fig = px.scatter(mid_away, x='PmA', y=(mid_away['FTAG'] > mid_away['FTHG']).astype(int),
                        trendline="ols", labels={"x":"Probabilité implicite marché", "y":"Victoire away réelle"})
        fig.add_shape(type="line", x0=0, y0=0, x1=1, y1=1, line=dict(color="red", dash="dash"))
        st.plotly_chart(fig, use_container_width=True)
        
        mid_away['EV_away'] = mid_away['PmA'] * mid_away['B365A'] - 1
        value_bets = mid_away[mid_away['EV_away'] > 0.05][['HomeTeam','AwayTeam','B365A','PmA','EV_away']].head(15)
        st.subheader("🔥 Value Bets Mid-Range Away")
        st.dataframe(value_bets.style.format({"EV_away": "{:.1%}"}))
        
        csv = mid_away.to_csv(index=False).encode()
        st.download_button("⬇️ Télécharger Value Bets CSV", csv, "value_bets_mid_range.csv", "text/csv")
        
        st.success(f"✅ Analyse terminée ! Edge mid-away détecté : **+{edge:.1f} points**")

else:
    st.info("👈 Choisis tes ligues et clique sur Lancer l'analyse")

st.caption("CoteStruct Pro • Déployé gratuitement sur Streamlit Cloud")
