import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="Suivi IA & semi-conducteurs",
    page_icon="📈",
    layout="wide",
)

ENTREPRISES = {
    "NVDA": "NVIDIA",
    "TSM": "TSMC",
    "AVGO": "Broadcom",
    "ANET": "Arista Networks",
}

st.title("📈 Suivi des entreprises de l’IA et des semi-conducteurs")
st.caption(
    "Tableau de bord open source consacré à quatre entreprises de l’écosystème "
    "de l’intelligence artificielle et des infrastructures de centres de données."
)

st.info(
    "Projet à vocation pédagogique uniquement. Les données de marché peuvent être "
    "retardées, incomplètes ou indisponibles. Ce tableau de bord ne constitue pas "
    "un conseil en investissement."
)

@st.cache_data(ttl=900, show_spinner=False)
def charger_historique(tickers, periode):
    return yf.download(
        tickers=list(tickers),
        period=periode,
        interval="1d",
        auto_adjust=True,
        progress=False,
        group_by="ticker",
        threads=True,
    )

@st.cache_data(ttl=900, show_spinner=False)
def charger_informations(ticker):
    return yf.Ticker(ticker).info

periode_libelle = st.sidebar.selectbox(
    "Période d’historique",
    ["1 mois", "3 mois", "6 mois", "1 an", "2 ans", "5 ans"],
    index=3,
)

correspondance_periodes = {
    "1 mois": "1mo",
    "3 mois": "3mo",
    "6 mois": "6mo",
    "1 an": "1y",
    "2 ans": "2y",
    "5 ans": "5y",
}
periode = correspondance_periodes[periode_libelle]

with st.spinner("Chargement des données de marché…"):
    try:
        historique = charger_historique(tuple(ENTREPRISES.keys()), periode)
    except Exception as erreur:
        st.error(f"Impossible de récupérer les données de marché : {erreur}")
        st.stop()

if historique is None or historique.empty:
    st.error("Aucune donnée de marché n’a été reçue. Réessayez un peu plus tard.")
    st.stop()

dernieres_valeurs = {}
variations_journalieres = {}

for ticker in ENTREPRISES:
    try:
        clotures = historique[ticker]["Close"].dropna()
        if len(clotures) >= 2:
            dernieres_valeurs[ticker] = float(clotures.iloc[-1])
            variations_journalieres[ticker] = (
                float(clotures.iloc[-1]) / float(clotures.iloc[-2]) - 1
            ) * 100
    except (KeyError, TypeError):
        continue

st.subheader("Vue d’ensemble des marchés")
colonnes = st.columns(4)

for colonne, ticker in zip(colonnes, ENTREPRISES):
    with colonne:
        if ticker in dernieres_valeurs:
            colonne.metric(
                label=f"{ENTREPRISES[ticker]} ({ticker})",
                value=f"${dernieres_valeurs[ticker]:,.2f}",
                delta=f"{variations_journalieres[ticker]:+.2f} %",
            )
        else:
            colonne.metric(
                label=f"{ENTREPRISES[ticker]} ({ticker})",
                value="Indisponible",
            )

st.caption(
    "Dernière observation disponible dans les données sélectionnées. "
    "Les cours sont affichés en dollars américains (USD)."
)

st.subheader("Comparaison des performances")
performances = pd.DataFrame(index=historique.index)

for ticker in ENTREPRISES:
    try:
        serie = historique[ticker]["Close"].dropna()
        if not serie.empty:
            performances[ticker] = (serie / serie.iloc[0]) * 100
    except (KeyError, TypeError):
        pass

if not performances.empty:
    donnees_graphique = performances.reset_index().melt(
        id_vars=performances.index.name or "Date",
        var_name="Symbole",
        value_name="Valeur indicielle",
    )
    colonne_date = performances.index.name or "Date"
    figure = px.line(
        donnees_graphique,
        x=colonne_date,
        y="Valeur indicielle",
        color="Symbole",
        title="Performance indicielle (base 100 au début de la période)",
        labels={
            "Valeur indicielle": "Indice (100 = valeur de départ)",
            "Symbole": "Entreprise",
            colonne_date: "Date",
        },
    )
    figure.update_layout(legend_title_text="Entreprise", hovermode="x unified")
    st.plotly_chart(figure, use_container_width=True)
else:
    st.warning("Les données historiques sont insuffisantes pour afficher le graphique.")

st.subheader("Informations sur les entreprises")

for ticker, entreprise in ENTREPRISES.items():
    with st.expander(f"{entreprise} — {ticker}"):
        try:
            informations = charger_informations(ticker)
            gauche, droite = st.columns(2)
            gauche.write(f"**Secteur :** {informations.get('sector', 'Non disponible')}")
            gauche.write(f"**Activité :** {informations.get('industry', 'Non disponible')}")
            droite.write(
                f"**Capitalisation boursière :** "
                f"{informations.get('marketCap', 'Non disponible')}"
            )
            droite.write(f"**Site internet :** {informations.get('website', 'Non disponible')}")
            resume = informations.get("longBusinessSummary")
            if resume:
                st.write(resume)
        except Exception:
            st.warning("Les informations sur cette entreprise sont momentanément indisponibles.")

st.divider()
st.caption(
    "Source des données : Yahoo Finance via yfinance. La disponibilité et les conditions "
    "d’utilisation des données peuvent évoluer. Ce projet indépendant n’est affilié "
    "à aucune des entreprises présentées."
)
