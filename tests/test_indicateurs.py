from datetime import datetime

import numpy as np
import pandas as pd
import pytest

import indicateurs as ind


@pytest.fixture
def serie_croissante():
    index = pd.bdate_range("2024-01-01", periods=300)
    return pd.Series(np.linspace(100, 200, 300), index=index)


def test_base_100_commence_a_100(serie_croissante):
    resultat = ind.base_100(serie_croissante)
    assert resultat.iloc[0] == pytest.approx(100)
    assert resultat.iloc[-1] == pytest.approx(200)


def test_rsi_bornes_et_hausse_continue(serie_croissante):
    valeurs = ind.rsi(serie_croissante).dropna()
    assert ((valeurs >= 0) & (valeurs <= 100)).all()
    assert valeurs.iloc[-1] == pytest.approx(100)


def test_rsi_alternance_proche_de_50():
    index = pd.bdate_range("2024-01-01", periods=200)
    serie = pd.Series([100 + (i % 2) for i in range(200)], index=index, dtype=float)
    assert ind.rsi(serie).iloc[-1] == pytest.approx(50, abs=5)


def test_macd_colonnes(serie_croissante):
    m = ind.macd(serie_croissante)
    assert list(m.columns) == ["MACD", "Signal", "Histogramme"]
    assert (m["Histogramme"] - (m["MACD"] - m["Signal"])).abs().max() < 1e-9


def test_bollinger_ordre(serie_croissante):
    b = ind.bandes_bollinger(serie_croissante).dropna()
    assert (b["Haute"] >= b["Milieu"]).all() and (b["Milieu"] >= b["Basse"]).all()


def test_drawdown_max():
    serie = pd.Series([100, 120, 60, 90, 130], index=pd.bdate_range("2024-01-01", periods=5), dtype=float)
    assert ind.drawdown_max(serie) == pytest.approx(-50)


def test_beta_de_lindice_vaut_1():
    rng = np.random.default_rng(0)
    r = pd.Series(rng.normal(0, 0.01, 250))
    assert ind.beta(r, r) == pytest.approx(1)
    assert ind.beta(2 * r, r) == pytest.approx(2)


def test_dca_prix_constant():
    index = pd.bdate_range("2024-01-01", "2024-06-28")
    serie = pd.Series(50.0, index=index)
    res = ind.simuler_dca(serie, 100, "MS")
    assert res["Investi"].iloc[-1] == pytest.approx(600)  # 6 mois
    assert res["Valeur"].iloc[-1] == pytest.approx(600)


def test_dca_hebdomadaire_et_fuseau():
    index = pd.bdate_range("2024-01-01", periods=20, tz="America/New_York")
    serie = pd.Series(10.0, index=index)
    res = ind.simuler_dca(serie, 10, "W-MON")
    assert res["Investi"].iloc[-1] == pytest.approx(40)
    assert res.index.tz is not None


def test_tableau_rendements(serie_croissante):
    t = ind.tableau_rendements(serie_croissante.to_frame("X"))
    assert t.loc["X", "Période"] == pytest.approx(100)
    assert t.loc["X", "1 sem."] > 0


@pytest.mark.parametrize(
    "moment, code",
    [
        (datetime(2026, 12, 7, 10, 0), "ouvert"),   # lundi
        (datetime(2026, 12, 7, 7, 0), "pre"),
        (datetime(2026, 12, 7, 17, 0), "post"),
        (datetime(2026, 12, 7, 22, 0), "ferme"),
        (datetime(2026, 12, 5, 12, 0), "ferme"),    # samedi
    ],
)
def test_statut_marche(moment, code):
    assert ind.statut_marche_us(moment.replace(tzinfo=ind.NEW_YORK))[0] == code


def test_format_grand_nombre():
    assert ind.format_grand_nombre(4.2e12) == "4.20 T$"
    assert ind.format_grand_nombre(None) == "—"
