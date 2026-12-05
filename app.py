"""Suivi IA & semi-conducteurs — tableau de bord Streamlit en temps réel.

Lancer : streamlit run app.py
"""
from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf
from plotly.subplots import make_subplots

import indicateurs as ind

st.set_page_config(page_title="Suivi IA & semi-conducteurs", page_icon="📈", layout="wide")

# --------------------------------------------------------------------------- #
# Paramètres
# --------------------------------------------------------------------------- #
ENTREPRISES = {
    "NVDA": "NVIDIA",
    "TSM": "TSMC",
    "AVGO": "Broadcom",
    "ANET": "Arista Networks",
}
SUGGESTIONS = {
    "AMD": "AMD", "ASML": "ASML", "MU": "Micron", "INTC": "Intel", "QCOM": "Qualcomm",
    "ARM": "Arm", "MRVL": "Marvell", "SMCI": "Super Micro", "MSFT": "Microsoft",
    "GOOGL": "Alphabet", "META": "Meta", "AMZN": "Amazon", "VRT": "Vertiv",
}
INDICES = {
    "SOXX": "iShares Semiconductor ETF",
    "SMH": "VanEck Semiconductor ETF",
    "QQQ": "Nasdaq 100 (QQQ)",
    "^GSPC": "S&P 500",
}
PERIODES = {
    "1 mois": pd.DateOffset(months=1),
    "3 mois": pd.DateOffset(months=3),
    "6 mois": pd.DateOffset(months=6),
    "Depuis 1er janv.": None,
    "1 an": pd.DateOffset(years=1),
    "2 ans": pd.DateOffset(years=2),
    "5 ans": pd.DateOffset(years=5),
    "10 ans": pd.DateOffset(years=10),
}
CHANGE = "EURUSD=X"
PALETTE = px.colors.qualitative.Bold
PARIS = ZoneInfo("Europe/Paris")
NY = ind.NEW_YORK


# --------------------------------------------------------------------------- #
# Accès aux données (mises en cache, partagées entre visiteurs)
# --------------------------------------------------------------------------- #
@st.cache_data(ttl=300, show_spinner=False)
def charger_quotidien(tickers: tuple[str, ...]) -> pd.DataFrame:
    """10 ans d'historique journalier en une requête (OHLCV, colonnes multi-niveaux)."""
    return yf.download(list(tickers), period="10y", interval="1d", auto_adjust=True,
                       progress=False, group_by="column", threads=True)


@st.cache_data(ttl=20, show_spinner=False)
def charger_intraday(tickers: tuple[str, ...]) -> pd.DataFrame:
    """Barres d'une minute (avec pré-ouverture et après-clôture) des 5 dernières séances."""
    return yf.download(list(tickers), period="5d", interval="1m", prepost=True,
                       auto_adjust=True, progress=False, group_by="column", threads=True)


@st.cache_data(ttl=3600, show_spinner=False)
def charger_infos(ticker: str) -> dict:
    try:
        return yf.Ticker(ticker).info or {}
    except Exception:
        return {}


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def charger_resultats_trimestriels(ticker: str) -> pd.DataFrame:
    try:
        return yf.Ticker(ticker).quarterly_income_stmt
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=600, show_spinner=False)
def charger_actualites(ticker: str) -> list[dict]:
    try:
        brutes = yf.Ticker(ticker).news or []
    except Exception:
        return []
    articles = []
    for a in brutes:
        c = a.get("content", a)  # yfinance >= 0.2.50 imbrique les champs dans "content"
        lien = (c.get("canonicalUrl") or {}).get("url") or c.get("link")
        titre = c.get("title")
        if not (titre and lien):
            continue
        date = c.get("pubDate") or c.get("providerPublishTime")
        try:
            date = pd.to_datetime(date, unit="s" if isinstance(date, (int, float)) else None, utc=True)
        except Exception:
            date = None
        articles.append({
            "titre": titre,
            "lien": lien,
            "source": (c.get("provider") or {}).get("displayName") or c.get("publisher", ""),
            "date": date,
            "resume": c.get("summary", ""),
        })
    return articles


def colonne(df: pd.DataFrame, champ: str) -> pd.DataFrame:
    """Extrait un champ (Close, Volume…) en DataFrame dont les colonnes sont les symboles."""
    if df is None or df.empty or champ not in df.columns.get_level_values(0):
        return pd.DataFrame()
    resultat = df[champ]
    return resultat if isinstance(resultat, pd.DataFrame) else resultat.to_frame()


def index_new_york(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    idx = df.index if df.index.tz is not None else df.index.tz_localize("UTC")
    df.index = idx.tz_convert(NY)
    return df


def dates_seulement(index: pd.Index) -> np.ndarray:
    return np.array([d.date() for d in index])


# --------------------------------------------------------------------------- #
# Barre latérale
# --------------------------------------------------------------------------- #
st.sidebar.header("⚙️ Réglages")
choix = st.sidebar.multiselect(
    "Entreprises suivies",
    options=list(ENTREPRISES) + list(SUGGESTIONS),
    default=list(ENTREPRISES),
    format_func=lambda t: f"{t} — {ENTREPRISES.get(t) or SUGGESTIONS.get(t, t)}",
)
autres = st.sidebar.text_input("Autres symboles Yahoo (séparés par des virgules)", placeholder="ex. TSLA, 005930.KS")
for t in [x.strip().upper() for x in autres.split(",") if x.strip()]:
    if t not in choix:
        choix.append(t)
if not choix:
    st.warning("Sélectionnez au moins une entreprise dans la barre latérale.")
    st.stop()
NOMS = {t: ENTREPRISES.get(t) or SUGGESTIONS.get(t) or t for t in choix}
COULEURS = {t: PALETTE[i % len(PALETTE)] for i, t in enumerate(choix)}

indice = st.sidebar.selectbox("Indice de référence", list(INDICES), format_func=lambda t: INDICES[t])
periode_libelle = st.sidebar.selectbox("Période d'analyse", list(PERIODES), index=4)
devise = st.sidebar.radio("Devise d'affichage", ["USD", "EUR"], horizontal=True)

st.sidebar.divider()
st.sidebar.subheader("⚡ Temps réel")
live = st.sidebar.toggle("Actualisation automatique", value=True)
frequence_maj = st.sidebar.select_slider("Fréquence", options=[15, 30, 60, 120], value=30,
                                         format_func=lambda s: f"{s} s", disabled=not live)
seuil_alerte = st.sidebar.slider("Alerte si variation du jour ≥ (%)", 1.0, 10.0, 3.0, 0.5)
taux_sans_risque = st.sidebar.number_input("Taux sans risque annuel (%) pour le Sharpe", 0.0, 10.0, 4.0, 0.25) / 100

# --------------------------------------------------------------------------- #
# En-tête
# --------------------------------------------------------------------------- #
st.title("📈 Suivi IA & semi-conducteurs")
st.caption("Cours en quasi temps réel, analyse technique, risque, fondamentaux et simulateur d'investissement.")

with st.spinner("Chargement de l'historique…"):
    try:
        quotidien = charger_quotidien(tuple(choix) + (indice, CHANGE))
    except Exception as erreur:
        st.error(f"Impossible de récupérer les données de marché : {erreur}")
        st.stop()

clotures_toutes = colonne(quotidien, "Close")
if clotures_toutes.empty:
    st.error("Aucune donnée reçue de Yahoo Finance. Réessayez dans quelques instants.")
    st.stop()

manquants = [t for t in choix if t not in clotures_toutes or clotures_toutes[t].dropna().empty]
if manquants:
    st.warning(f"Symboles introuvables ou sans données : {', '.join(manquants)}")
    choix = [t for t in choix if t not in manquants]
    if not choix:
        st.stop()

clotures = clotures_toutes[choix].dropna(how="all")
cloture_indice = clotures_toutes[indice].dropna() if indice in clotures_toutes else None
eurusd_quotidien = clotures_toutes[CHANGE].dropna() if CHANGE in clotures_toutes else None

fin_hist = clotures.index[-1]
debut_periode = (pd.Timestamp(year=fin_hist.year, month=1, day=1, tz=fin_hist.tz)
                 if PERIODES[periode_libelle] is None else fin_hist - PERIODES[periode_libelle])


def sur_periode(obj):
    return obj[obj.index >= debut_periode]


# --------------------------------------------------------------------------- #
# Panneau temps réel (fragment ré-exécuté automatiquement)
# --------------------------------------------------------------------------- #
@st.fragment(run_every=frequence_maj if live else None)
def panneau_temps_reel():
    code, libelle = ind.statut_marche_us()
    pastille = {"ouvert": "🟢", "pre": "🟡", "post": "🟠", "ferme": "🔴"}[code]
    maintenant = datetime.now(PARIS)
    gauche, droite = st.columns([3, 2])
    gauche.markdown(f"#### {pastille} {libelle}")
    droite.markdown(
        f"<div style='text-align:right;opacity:.75'>Paris {maintenant:%H:%M:%S} · New York "
        f"{maintenant.astimezone(NY):%H:%M} · mise à jour "
        f"{'toutes les ' + str(frequence_maj) + ' s' if live else 'manuelle'}</div>",
        unsafe_allow_html=True,
    )

    try:
        intraday = charger_intraday(tuple(choix) + (CHANGE,))
    except Exception as erreur:
        st.warning(f"Cotations intrajournalières indisponibles : {erreur}")
        return
    cl_intra = colonne(intraday, "Close")
    if cl_intra.empty:
        st.warning("Cotations intrajournalières indisponibles pour le moment.")
        return
    cl_intra = index_new_york(cl_intra)

    taux = 1.0
    if devise == "EUR" and CHANGE in cl_intra and not cl_intra[CHANGE].dropna().empty:
        taux = float(cl_intra[CHANGE].dropna().iloc[-1])
    symbole = "€" if devise == "EUR" else "$"

    variations_seance = {}
    cartes = st.columns(min(len(choix), 4))
    for i, t in enumerate(choix):
        s = cl_intra[t].dropna() if t in cl_intra else pd.Series(dtype=float)
        carte = cartes[i % len(cartes)]
        if s.empty:
            carte.metric(f"{NOMS[t]} ({t})", "—", border=True)
            continue
        date_seance = s.index[-1].date()
        seance = s[dates_seulement(s.index) == date_seance]
        hist = clotures[t].dropna()
        precedentes = hist[dates_seulement(hist.index) < date_seance]
        prix = float(s.iloc[-1])
        ref = float(precedentes.iloc[-1]) if not precedentes.empty else float(seance.iloc[0])
        variation = (prix / ref - 1) * 100
        variations_seance[t] = (seance / ref - 1) * 100
        carte.metric(
            f"{NOMS[t]} ({t})",
            f"{prix / taux:,.2f} {symbole}".replace(",", " "),
            f"{variation:+.2f} %",
            help=f"Dernière cotation à {s.index[-1]:%H:%M} (heure de New York), "
                 f"comparée à la clôture précédente ({ref / taux:,.2f} {symbole}).",
            chart_data=seance.resample("5min").last().dropna().round(2).tolist(),
            chart_type="area",
            border=True,
        )
        # Alerte une seule fois par séance et par symbole
        cle = f"alerte_{t}_{date_seance}"
        if abs(variation) >= seuil_alerte and not st.session_state.get(cle):
            st.session_state[cle] = True
            st.toast(f"{'🚀' if variation > 0 else '⚠️'} {NOMS[t]} : {variation:+.2f} % aujourd'hui", icon="🔔")

    if variations_seance:
        fig = go.Figure()
        for t, serie in variations_seance.items():
            fig.add_scatter(x=serie.index, y=serie.values, name=t, mode="lines",
                            line=dict(color=COULEURS[t], width=2),
                            hovertemplate="%{y:+.2f} %<extra>" + t + "</extra>")
        fig.add_hline(y=0, line_dash="dot", opacity=0.5)
        for h, m in ((9, 30), (16, 0)):
            premier = next(iter(variations_seance.values())).index[0]
            fig.add_vline(x=premier.replace(hour=h, minute=m), line_dash="dash", opacity=0.25)
        fig.update_layout(height=320, margin=dict(l=10, r=10, t=40, b=10), hovermode="x unified",
                          title="Variation pendant la séance vs clôture précédente (%) — heure de New York",
                          legend=dict(orientation="h", y=1.15, x=1, xanchor="right"))
        st.plotly_chart(fig, width="stretch")
    st.caption("Cotations Yahoo Finance (barres d'une minute, pré-ouverture et après-clôture incluses). "
               "Selon la place de cotation, un léger différé est possible. Jours fériés US non pris en compte "
               "dans le statut du marché.")


panneau_temps_reel()
st.divider()

# --------------------------------------------------------------------------- #
# Onglets d'analyse
# --------------------------------------------------------------------------- #
onglets = st.tabs(["📊 Performance", "🕯️ Analyse technique", "⚠️ Risque", "💼 Fondamentaux",
                   "💰 Simulateur", "📰 Actualités", "⬇️ Export"])

# ---- Performance ---------------------------------------------------------- #
with onglets[0]:
    perf = sur_periode(clotures)
    fig = go.Figure()
    for t in choix:
        b = ind.base_100(perf[t])
        fig.add_scatter(x=b.index, y=b.values, name=t, line=dict(color=COULEURS[t], width=2))
    if cloture_indice is not None:
        b = ind.base_100(sur_periode(cloture_indice))
        fig.add_scatter(x=b.index, y=b.values, name=INDICES[indice],
                        line=dict(color="grey", dash="dash", width=2))
    fig.update_layout(title=f"Performance sur {periode_libelle.lower()} (base 100)", height=450,
                      hovermode="x unified", yaxis_title="Indice (100 = départ)",
                      legend=dict(orientation="h", y=1.1, x=1, xanchor="right"))
    st.plotly_chart(fig, width="stretch")

    st.markdown("##### Rendements")
    tableau = ind.tableau_rendements(pd.concat([clotures, cloture_indice.rename(indice)], axis=1)
                                     if cloture_indice is not None else clotures)
    tableau["Période"] = [(ind.base_100(sur_periode(clotures_toutes[t])).iloc[-1] - 100) for t in tableau.index]
    tableau = tableau.rename(columns={"Période": f"Sur {periode_libelle.lower()}"})
    tableau.index = [f"{t} — {NOMS.get(t, INDICES.get(t, t))}" for t in tableau.index]
    st.dataframe(
        tableau.style.format("{:+.1f} %", na_rep="—").map(
            lambda v: "" if pd.isna(v) else f"color: {'#16a34a' if v >= 0 else '#dc2626'}"),
        width="stretch",
    )

# ---- Analyse technique ---------------------------------------------------- #
with onglets[1]:
    t = st.selectbox("Entreprise", choix, format_func=lambda x: f"{NOMS[x]} ({x})", key="tech")
    ohlc = pd.DataFrame({c: colonne(quotidien, c)[t] for c in ["Open", "High", "Low", "Close", "Volume"]}).dropna()
    complet = ohlc["Close"]
    mm50, mm200 = ind.moyenne_mobile(complet, 50), ind.moyenne_mobile(complet, 200)
    boll = ind.bandes_bollinger(complet)
    valeurs_rsi = ind.rsi(complet)
    valeurs_macd = ind.macd(complet)
    vue = sur_periode(ohlc)

    fig = make_subplots(rows=4, cols=1, shared_xaxes=True, vertical_spacing=0.03,
                        row_heights=[0.55, 0.13, 0.16, 0.16],
                        subplot_titles=("", "Volume", "RSI (14)", "MACD"))
    fig.add_candlestick(x=vue.index, open=vue["Open"], high=vue["High"], low=vue["Low"], close=vue["Close"],
                        name="Cours", row=1, col=1)
    for serie, nom, style in ((sur_periode(boll["Haute"]), "Bollinger haute", dict(color="rgba(120,120,120,.5)", dash="dot")),
                              (sur_periode(boll["Basse"]), "Bollinger basse", dict(color="rgba(120,120,120,.5)", dash="dot")),
                              (sur_periode(mm50), "MM 50 j", dict(color="#f59e0b", width=1.5)),
                              (sur_periode(mm200), "MM 200 j", dict(color="#6366f1", width=1.5))):
        fig.add_scatter(x=serie.index, y=serie.values, name=nom, line=style, row=1, col=1)
    couleurs_vol = np.where(vue["Close"] >= vue["Open"], "#16a34a", "#dc2626")
    fig.add_bar(x=vue.index, y=vue["Volume"], marker_color=couleurs_vol, name="Volume", showlegend=False, row=2, col=1)
    r = sur_periode(valeurs_rsi)
    fig.add_scatter(x=r.index, y=r.values, name="RSI", line=dict(color="#0ea5e9"), showlegend=False, row=3, col=1)
    for niveau in (30, 70):
        fig.add_hline(y=niveau, line_dash="dot", opacity=0.5, row=3, col=1)
    m = sur_periode(valeurs_macd)
    fig.add_bar(x=m.index, y=m["Histogramme"], name="Histogramme",
                marker_color=np.where(m["Histogramme"] >= 0, "#16a34a", "#dc2626"), showlegend=False, row=4, col=1)
    fig.add_scatter(x=m.index, y=m["MACD"], name="MACD", line=dict(color="#111827", width=1.2), showlegend=False, row=4, col=1)
    fig.add_scatter(x=m.index, y=m["Signal"], name="Signal", line=dict(color="#f97316", width=1.2), showlegend=False, row=4, col=1)
    fig.update_layout(height=850, xaxis_rangeslider_visible=False, hovermode="x unified",
                      legend=dict(orientation="h", y=1.02, x=0, xanchor="left"), margin=dict(t=40))
    fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"])])
    st.plotly_chart(fig, width="stretch")

    st.markdown("##### Constats techniques")
    for niveau, texte in ind.signaux_techniques(complet):
        (st.warning if niveau == "warning" else st.info)(texte)
    st.caption("Ces constats décrivent l'état des indicateurs ; ils ne constituent pas un signal d'achat ou de vente.")

# ---- Risque --------------------------------------------------------------- #
with onglets[2]:
    vue = sur_periode(clotures)
    risque = ind.tableau_risque(vue, sur_periode(cloture_indice) if cloture_indice is not None else None,
                                taux_sans_risque)
    risque = risque.rename(columns={"Bêta vs indice": f"Bêta vs {indice}"})
    risque.index = [f"{t} — {NOMS[t]}" for t in risque.index]
    st.dataframe(risque.style.format("{:.2f}", na_rep="—"), width="stretch")
    with st.expander("Comment lire ces indicateurs ?"):
        st.markdown(
            "- **Volatilité annualisée** : amplitude moyenne des variations quotidiennes, ramenée à un an.\n"
            "- **Perte max. depuis un sommet** (*max drawdown*) : pire baisse entre un plus haut et un plus bas sur la période.\n"
            "- **Ratio de Sharpe** : rendement excédentaire par unité de risque (au-delà de 1 = bon, selon l'usage courant).\n"
            f"- **Bêta** : sensibilité aux mouvements de {INDICES[indice]} (1,5 = bouge en moyenne 1,5 fois plus)."
        )
    g, d = st.columns(2)
    correlations = ind.rendements_journaliers(vue).corr()
    fig = px.imshow(correlations, text_auto=".2f", color_continuous_scale="RdBu_r", zmin=-1, zmax=1,
                    title="Corrélation des rendements quotidiens")
    g.plotly_chart(fig, width="stretch")
    fig = go.Figure()
    for t in choix:
        dd = ind.serie_drawdown(vue[t])
        fig.add_scatter(x=dd.index, y=dd.values, name=t, line=dict(color=COULEURS[t], width=1.5))
    fig.update_layout(title="Recul depuis le plus haut (%)", hovermode="x unified", yaxis_ticksuffix=" %")
    d.plotly_chart(fig, width="stretch")

# ---- Fondamentaux --------------------------------------------------------- #
with onglets[3]:
    with st.spinner("Chargement des fondamentaux…"):
        infos = {t: charger_infos(t) for t in choix}

    def champ(info, cle, mode="brut"):
        v = info.get(cle)
        if v is None:
            return "—"
        if mode == "argent":
            return ind.format_grand_nombre(v)
        if mode == "pct":
            return ind.format_pourcentage(v)
        if mode == "multiple":
            return f"{v:.1f}×" if isinstance(v, (int, float)) else "—"
        return v

    lignes = {
        "Capitalisation": ("marketCap", "argent"),
        "Valeur d'entreprise": ("enterpriseValue", "argent"),
        "PER (12 derniers mois)": ("trailingPE", "multiple"),
        "PER prévisionnel": ("forwardPE", "multiple"),
        "PEG": ("trailingPegRatio", "multiple"),
        "Prix / ventes": ("priceToSalesTrailing12Months", "multiple"),
        "Chiffre d'affaires (12 m)": ("totalRevenue", "argent"),
        "Croissance du CA (sur 1 an)": ("revenueGrowth", "pct"),
        "Marge brute": ("grossMargins", "pct"),
        "Marge opérationnelle": ("operatingMargins", "pct"),
        "Marge nette": ("profitMargins", "pct"),
        "Rentabilité des capitaux propres": ("returnOnEquity", "pct"),
        "Trésorerie": ("totalCash", "argent"),
        "Dette totale": ("totalDebt", "argent"),
        "Rendement du dividende": ("dividendYield", "brut"),
    }
    table = pd.DataFrame({t: {lib: champ(infos[t], cle, mode) for lib, (cle, mode) in lignes.items()} for t in choix})
    # dividendYield est déjà exprimé en % dans les versions récentes de Yahoo
    table.loc["Rendement du dividende"] = [
        f"{infos[t]['dividendYield']:.2f} %" if isinstance(infos[t].get("dividendYield"), (int, float)) else "—"
        for t in choix]

    objectifs = {}
    for t in choix:
        cible, cours = infos[t].get("targetMeanPrice"), infos[t].get("currentPrice") or infos[t].get("regularMarketPrice")
        objectifs[t] = (f"{cible:,.2f} $ ({(cible / cours - 1) * 100:+.0f} %)"
                        if isinstance(cible, (int, float)) and isinstance(cours, (int, float)) and cours else "—")
    table.loc["Objectif moyen des analystes"] = pd.Series(objectifs)
    table.loc["Nombre d'analystes"] = [infos[t].get("numberOfAnalystOpinions", "—") for t in choix]
    table.columns = [f"{NOMS[t]} ({t})" for t in choix]
    st.dataframe(table.astype(str), width="stretch", height=650)
    st.caption("Source : Yahoo Finance. Champs parfois absents ; dates de référence variables selon les publications.")

    st.markdown("##### Résultats trimestriels")
    t = st.selectbox("Entreprise", choix, format_func=lambda x: f"{NOMS[x]} ({x})", key="fonda")
    trimestriel = charger_resultats_trimestriels(t)
    postes = {"Total Revenue": "Chiffre d'affaires", "Operating Income": "Résultat opérationnel",
              "Net Income": "Résultat net"}
    if trimestriel is not None and not trimestriel.empty:
        donnees = trimestriel.reindex([p for p in postes if p in trimestriel.index]).T.sort_index()
        donnees = donnees.dropna(how="all").rename(columns=postes)
        if not donnees.empty:
            donnees.index = [f"T{(d.month - 1) // 3 + 1} {d.year}" for d in pd.to_datetime(donnees.index)]
            fig = px.bar(donnees / 1e9, barmode="group", labels={"value": "Md$", "index": "Trimestre", "variable": ""},
                         title=f"{NOMS[t]} — résultats trimestriels (milliards $)")
            if "Chiffre d'affaires" in donnees and "Résultat opérationnel" in donnees:
                marge = donnees["Résultat opérationnel"] / donnees["Chiffre d'affaires"] * 100
                fig.add_scatter(x=marge.index, y=marge.values, name="Marge opérationnelle (%)", yaxis="y2",
                                mode="lines+markers", line=dict(color="#111827"))
                fig.update_layout(yaxis2=dict(overlaying="y", side="right", ticksuffix=" %", showgrid=False))
            fig.update_layout(legend=dict(orientation="h", y=1.12, x=1, xanchor="right"))
            st.plotly_chart(fig, width="stretch")
        else:
            st.info("Résultats trimestriels indisponibles pour ce symbole.")
    else:
        st.info("Résultats trimestriels indisponibles pour ce symbole.")

# ---- Simulateur DCA ------------------------------------------------------- #
with onglets[4]:
    st.markdown("Et si vous aviez investi régulièrement ? Le montant est réparti à parts égales entre les titres choisis.")
    c1, c2, c3, c4 = st.columns(4)
    titres_dca = c1.multiselect("Titres", choix, default=choix[:1], format_func=lambda x: NOMS[x])
    montant = c2.number_input(f"Montant par versement ({devise})", 10, 100_000, 200, 50)
    freq_lib = c3.selectbox("Fréquence", ["Mensuel", "Hebdomadaire", "Trimestriel"])
    debut_dca = c4.date_input("Début", value=(fin_hist - pd.DateOffset(years=3)).date(),
                              min_value=clotures.index[0].date(), max_value=fin_hist.date())
    if titres_dca:
        frequence = {"Mensuel": "MS", "Hebdomadaire": "W-MON", "Trimestriel": "QS"}[freq_lib]
        total = None
        for t in titres_dca:
            prix = clotures[t].dropna()
            prix = prix[dates_seulement(prix.index) >= debut_dca]
            if devise == "EUR" and eurusd_quotidien is not None:
                fx = eurusd_quotidien.copy()
                fx.index = pd.DatetimeIndex(dates_seulement(fx.index))
                fx = fx.reindex(pd.DatetimeIndex(dates_seulement(prix.index))).ffill().bfill()
                prix = prix / fx.values
            res = ind.simuler_dca(prix, montant / len(titres_dca), frequence)
            total = res[["Investi", "Valeur"]] if total is None else total.add(res[["Investi", "Valeur"]], fill_value=0)
        if total is not None and not total.empty:
            investi, valeur = total["Investi"].iloc[-1], total["Valeur"].iloc[-1]
            m1, m2, m3 = st.columns(3)
            sym = "€" if devise == "EUR" else "$"
            m1.metric("Total investi", f"{investi:,.0f} {sym}".replace(",", " "))
            m2.metric("Valeur aujourd'hui", f"{valeur:,.0f} {sym}".replace(",", " "),
                      f"{(valeur / investi - 1) * 100:+.1f} %" if investi else None)
            m3.metric("Plus ou moins-value", f"{valeur - investi:+,.0f} {sym}".replace(",", " "))
            fig = go.Figure()
            fig.add_scatter(x=total.index, y=total["Valeur"], name="Valeur du portefeuille", fill="tozeroy",
                            line=dict(color="#6366f1"))
            fig.add_scatter(x=total.index, y=total["Investi"], name="Montant investi", line=dict(color="grey", dash="dash"))
            fig.update_layout(height=420, hovermode="x unified", yaxis_title=devise,
                              legend=dict(orientation="h", y=1.1, x=1, xanchor="right"))
            st.plotly_chart(fig, width="stretch")
            st.caption("Hors frais, fiscalité et dividendes réinvestis (les cours sont ajustés des dividendes). "
                       "Les performances passées ne préjugent pas des performances futures.")

# ---- Actualités ----------------------------------------------------------- #
with onglets[5]:
    t = st.selectbox("Entreprise", choix, format_func=lambda x: f"{NOMS[x]} ({x})", key="news")
    articles = charger_actualites(t)
    if not articles:
        st.info("Aucune actualité disponible pour le moment.")
    for a in articles[:12]:
        date = f"{a['date'].tz_convert(PARIS):%d/%m %H:%M}" if a["date"] is not None and pd.notna(a["date"]) else ""
        st.markdown(f"**[{a['titre']}]({a['lien']})**  \n<small>{a['source']} · {date}</small>", unsafe_allow_html=True)
        if a["resume"]:
            st.caption(a["resume"][:280] + ("…" if len(a["resume"]) > 280 else ""))

# ---- Export --------------------------------------------------------------- #
with onglets[6]:
    st.markdown("Fichiers CSV au format français (séparateur « ; », virgule décimale), prêts pour Excel.")
    vue = sur_periode(clotures)
    vue_export = vue.copy()
    vue_export.index = vue_export.index.strftime("%Y-%m-%d")
    st.download_button("Cours de clôture ajustés", vue_export.to_csv(sep=";", decimal=",").encode("utf-8-sig"),
                       file_name=f"cours_{periode_libelle.replace(' ', '_')}.csv", mime="text/csv")
    t = st.selectbox("Indicateurs techniques pour", choix, format_func=lambda x: NOMS[x], key="export")
    serie = clotures[t].dropna()
    indicateurs_df = pd.concat([serie.rename("Cloture"), ind.moyenne_mobile(serie, 50).rename("MM50"),
                                ind.moyenne_mobile(serie, 200).rename("MM200"), ind.rsi(serie).rename("RSI14"),
                                ind.macd(serie), ind.bandes_bollinger(serie).add_prefix("Bollinger_")], axis=1)
    indicateurs_df = sur_periode(indicateurs_df)
    indicateurs_df.index = indicateurs_df.index.strftime("%Y-%m-%d")
    st.download_button(f"Indicateurs — {NOMS[t]}",
                       indicateurs_df.round(4).to_csv(sep=";", decimal=",").encode("utf-8-sig"),
                       file_name=f"indicateurs_{t}.csv", mime="text/csv")
    st.dataframe(indicateurs_df.tail(10).round(2), width="stretch")

st.divider()
st.caption("Source : Yahoo Finance via yfinance. Projet pédagogique, non affilié aux entreprises présentées. "
           "Ne constitue pas un conseil en investissement.")
