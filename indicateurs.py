"""Calculs purs (sans appel réseau) utilisés par le tableau de bord.

Toutes les fonctions prennent des séries / DataFrames pandas et sont testées
dans tests/test_indicateurs.py.
"""
from __future__ import annotations

from datetime import datetime, time
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

JOURS_BOURSE = 252
NEW_YORK = ZoneInfo("America/New_York")


# --------------------------------------------------------------------------- #
# Indicateurs techniques
# --------------------------------------------------------------------------- #
def base_100(serie: pd.Series) -> pd.Series:
    serie = serie.dropna()
    if serie.empty:
        return serie
    return serie / serie.iloc[0] * 100


def moyenne_mobile(serie: pd.Series, fenetre: int) -> pd.Series:
    return serie.rolling(fenetre, min_periods=fenetre).mean()


def rsi(serie: pd.Series, fenetre: int = 14) -> pd.Series:
    """RSI de Wilder (lissage exponentiel alpha = 1/fenetre)."""
    delta = serie.diff()
    gains = delta.clip(lower=0)
    pertes = -delta.clip(upper=0)
    moy_gains = gains.ewm(alpha=1 / fenetre, min_periods=fenetre, adjust=False).mean()
    moy_pertes = pertes.ewm(alpha=1 / fenetre, min_periods=fenetre, adjust=False).mean()
    rs = moy_gains / moy_pertes
    resultat = 100 - 100 / (1 + rs)
    # Aucune perte sur la fenêtre -> RSI = 100
    resultat = resultat.where(moy_pertes != 0, 100.0)
    return resultat.where(moy_gains.notna())


def macd(serie: pd.Series, rapide: int = 12, lente: int = 26, signal: int = 9) -> pd.DataFrame:
    ema_rapide = serie.ewm(span=rapide, adjust=False).mean()
    ema_lente = serie.ewm(span=lente, adjust=False).mean()
    ligne = ema_rapide - ema_lente
    ligne_signal = ligne.ewm(span=signal, adjust=False).mean()
    return pd.DataFrame(
        {"MACD": ligne, "Signal": ligne_signal, "Histogramme": ligne - ligne_signal}
    )


def bandes_bollinger(serie: pd.Series, fenetre: int = 20, ecarts: float = 2.0) -> pd.DataFrame:
    centre = moyenne_mobile(serie, fenetre)
    ecart_type = serie.rolling(fenetre, min_periods=fenetre).std()
    return pd.DataFrame(
        {"Milieu": centre, "Haute": centre + ecarts * ecart_type, "Basse": centre - ecarts * ecart_type}
    )


def signaux_techniques(clotures: pd.Series) -> list[tuple[str, str]]:
    """Liste de constats factuels (niveau, libellé) — pas des recommandations."""
    constats: list[tuple[str, str]] = []
    clotures = clotures.dropna()
    if len(clotures) < 30:
        return constats
    dernier = clotures.iloc[-1]

    valeur_rsi = rsi(clotures).iloc[-1]
    if pd.notna(valeur_rsi):
        if valeur_rsi >= 70:
            constats.append(("warning", f"RSI à {valeur_rsi:.0f} : zone de surachat (≥ 70)"))
        elif valeur_rsi <= 30:
            constats.append(("warning", f"RSI à {valeur_rsi:.0f} : zone de survente (≤ 30)"))
        else:
            constats.append(("info", f"RSI à {valeur_rsi:.0f} : zone neutre"))

    if len(clotures) >= 200:
        mm50 = moyenne_mobile(clotures, 50)
        mm200 = moyenne_mobile(clotures, 200)
        position = "au-dessus" if dernier > mm200.iloc[-1] else "en dessous"
        constats.append(("info", f"Cours {position} de sa moyenne mobile 200 jours"))
        ecart = (mm50 - mm200).dropna()
        if len(ecart) >= 2:
            changements = np.sign(ecart).diff().fillna(0)
            croisements = changements[changements != 0]
            if not croisements.empty:
                date = croisements.index[-1]
                type_croisement = "croisement haussier (golden cross)" if croisements.iloc[-1] > 0 \
                    else "croisement baissier (death cross)"
                constats.append(("info", f"Dernier {type_croisement} MM50/MM200 le {date:%d/%m/%Y}"))

    m = macd(clotures)
    if m["MACD"].iloc[-1] > m["Signal"].iloc[-1]:
        constats.append(("info", "MACD au-dessus de sa ligne de signal"))
    else:
        constats.append(("info", "MACD en dessous de sa ligne de signal"))
    return constats


# --------------------------------------------------------------------------- #
# Performance et risque
# --------------------------------------------------------------------------- #
def rendement_sur(serie: pd.Series, jours_calendaires: int | None = None, depuis: pd.Timestamp | None = None) -> float:
    """Rendement en % entre la clôture la plus proche d'une date passée et la dernière."""
    serie = serie.dropna()
    if serie.empty:
        return np.nan
    fin = serie.index[-1]
    if depuis is None:
        depuis = fin - pd.Timedelta(days=jours_calendaires)
    anterieurs = serie[serie.index <= depuis]
    if anterieurs.empty:
        return np.nan
    return (serie.iloc[-1] / anterieurs.iloc[-1] - 1) * 100


def tableau_rendements(clotures: pd.DataFrame) -> pd.DataFrame:
    lignes = {}
    for ticker in clotures.columns:
        s = clotures[ticker].dropna()
        if s.empty:
            continue
        debut_annee = pd.Timestamp(year=s.index[-1].year, month=1, day=1, tz=s.index.tz) - pd.Timedelta(days=1)
        lignes[ticker] = {
            "1 sem.": rendement_sur(s, 7),
            "1 mois": rendement_sur(s, 30),
            "3 mois": rendement_sur(s, 91),
            "Depuis 1er janv.": rendement_sur(s, depuis=debut_annee),
            "1 an": rendement_sur(s, 365),
            "Période": (s.iloc[-1] / s.iloc[0] - 1) * 100,
        }
    return pd.DataFrame(lignes).T


def rendements_journaliers(clotures: pd.DataFrame) -> pd.DataFrame:
    return clotures.pct_change(fill_method=None)


def volatilite_annualisee(rendements: pd.Series) -> float:
    return float(rendements.dropna().std() * np.sqrt(JOURS_BOURSE) * 100)


def serie_drawdown(clotures: pd.Series) -> pd.Series:
    clotures = clotures.dropna()
    return (clotures / clotures.cummax() - 1) * 100


def drawdown_max(clotures: pd.Series) -> float:
    dd = serie_drawdown(clotures)
    return float(dd.min()) if not dd.empty else np.nan


def ratio_sharpe(rendements: pd.Series, taux_sans_risque: float = 0.0) -> float:
    r = rendements.dropna()
    if r.std() == 0 or r.empty:
        return np.nan
    exces = r - taux_sans_risque / JOURS_BOURSE
    return float(exces.mean() / r.std() * np.sqrt(JOURS_BOURSE))


def beta(rendements_titre: pd.Series, rendements_indice: pd.Series) -> float:
    donnees = pd.concat([rendements_titre, rendements_indice], axis=1).dropna()
    if len(donnees) < 20:
        return np.nan
    variance = donnees.iloc[:, 1].var()
    if variance == 0:
        return np.nan
    return float(donnees.iloc[:, 0].cov(donnees.iloc[:, 1]) / variance)


def tableau_risque(clotures: pd.DataFrame, indice: pd.Series | None, taux_sans_risque: float = 0.0) -> pd.DataFrame:
    rend = rendements_journaliers(clotures)
    rend_indice = indice.pct_change(fill_method=None) if indice is not None else None
    lignes = {}
    for ticker in clotures.columns:
        lignes[ticker] = {
            "Volatilité annualisée (%)": volatilite_annualisee(rend[ticker]),
            "Perte max. depuis un sommet (%)": drawdown_max(clotures[ticker]),
            "Ratio de Sharpe": ratio_sharpe(rend[ticker], taux_sans_risque),
            "Bêta vs indice": beta(rend[ticker], rend_indice) if rend_indice is not None else np.nan,
        }
    return pd.DataFrame(lignes).T


# --------------------------------------------------------------------------- #
# Simulateur de versements périodiques (DCA)
# --------------------------------------------------------------------------- #
def simuler_dca(clotures: pd.Series, montant: float, frequence: str = "MS") -> pd.DataFrame:
    """Investit `montant` à la première séance de chaque période.

    frequence : "MS" (mensuel), "W-MON" (hebdomadaire), "QS" (trimestriel).
    Retourne un DataFrame journalier : Investi, Parts, Valeur.
    """
    clotures = clotures.dropna()
    if clotures.empty or montant <= 0:
        return pd.DataFrame(columns=["Investi", "Parts", "Valeur"])
    index_naif = clotures.index.tz_localize(None) if clotures.index.tz is not None else clotures.index
    s = pd.Series(clotures.values, index=index_naif)
    code_periode = {"MS": "M", "QS": "Q", "W-MON": "W"}.get(frequence, "M")
    dates_achat = [groupe.index[0] for _, groupe in s.groupby(s.index.to_period(code_periode))]

    achats = pd.Series(0.0, index=s.index)
    achats.loc[dates_achat] = montant
    parts = (achats / s).cumsum()
    investi = achats.cumsum()
    resultat = pd.DataFrame({"Investi": investi, "Parts": parts, "Valeur": parts * s})
    resultat.index = clotures.index
    return resultat


# --------------------------------------------------------------------------- #
# Marché et formatage
# --------------------------------------------------------------------------- #
def statut_marche_us(maintenant: datetime | None = None) -> tuple[str, str]:
    """Statut de la séance NYSE/Nasdaq (hors jours fériés). Retourne (code, libellé)."""
    maintenant = (maintenant or datetime.now(NEW_YORK)).astimezone(NEW_YORK)
    if maintenant.weekday() >= 5:
        return "ferme", "Marché fermé (week-end)"
    heure = maintenant.time()
    if time(4, 0) <= heure < time(9, 30):
        return "pre", "Pré-ouverture (pre-market)"
    if time(9, 30) <= heure < time(16, 0):
        return "ouvert", "Séance en cours"
    if time(16, 0) <= heure < time(20, 0):
        return "post", "Après-clôture (after-hours)"
    return "ferme", "Marché fermé"


def format_grand_nombre(valeur, devise: str = "$") -> str:
    if valeur is None or (isinstance(valeur, float) and np.isnan(valeur)):
        return "—"
    try:
        valeur = float(valeur)
    except (TypeError, ValueError):
        return "—"
    signe = "-" if valeur < 0 else ""
    valeur = abs(valeur)
    for seuil, suffixe in ((1e12, " T"), (1e9, " Md"), (1e6, " M"), (1e3, " k")):
        if valeur >= seuil:
            return f"{signe}{valeur / seuil:,.2f}{suffixe}{devise}".replace(",", " ")
    return f"{signe}{valeur:,.2f} {devise}".replace(",", " ")


def format_pourcentage(valeur, deja_en_pourcent: bool = False) -> str:
    if valeur is None:
        return "—"
    try:
        valeur = float(valeur)
    except (TypeError, ValueError):
        return "—"
    if np.isnan(valeur):
        return "—"
    if not deja_en_pourcent:
        valeur *= 100
    return f"{valeur:+.1f} %"
