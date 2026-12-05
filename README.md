# 📈 Suivi des entreprises de l'IA et des semi-conducteurs

Tableau de bord open source développé avec Streamlit pour suivre, **en quasi temps réel**, les entreprises cotées au cœur du calcul pour l'intelligence artificielle et des centres de données :

- NVIDIA (NVDA)
- TSMC (TSM)
- Broadcom (AVGO)
- Arista Networks (ANET)

D'autres titres peuvent être ajoutés depuis la barre latérale : AMD, ASML, Micron, Arm, Marvell… ou n'importe quel symbole Yahoo Finance.

## Fonctionnalités

**⚡ Temps réel**
- Cotations à la minute, pré-ouverture et après-clôture incluses, actualisées automatiquement (toutes les 15 à 120 s)
- Statut du marché américain (pré-ouverture, séance, après-clôture, fermé), heures de Paris et de New York
- Mini-graphique de la séance pour chaque titre et graphique comparatif des variations du jour
- Alertes (notifications) lorsqu'une variation dépasse un seuil choisi
- Affichage en USD ou en EUR (taux EUR/USD actualisé)

**📊 Analyse**
- Performance en base 100 face à un indice de référence (SOXX, SMH, QQQ, S&P 500), avec un tableau des rendements (1 semaine, 1 mois, 3 mois, depuis le 1er janvier, 1 an)
- Analyse technique : chandeliers, moyennes mobiles 50/200 jours, bandes de Bollinger, volume, RSI, MACD, avec les constats correspondants
- Risque : volatilité annualisée, perte maximale depuis un sommet, ratio de Sharpe, bêta, matrice de corrélation
- Fondamentaux : capitalisation, PER, marges, croissance, trésorerie, dette, objectif moyen des analystes, résultats trimestriels et marge opérationnelle
- Simulateur de versements périodiques (mensuel, hebdomadaire, trimestriel), en USD ou en EUR
- Actualités par entreprise
- Export CSV au format français, prêt pour Excel

## Lancer le projet sur son ordinateur

```bash
git clone https://github.com/holdingIsmaelKOULOUMBA/ai-semiconductor-tracker
cd ai-semiconductor-tracker
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Tests automatisés des calculs : `pip install pytest && pytest`

## Architecture

| Fichier | Rôle |
|---|---|
| `app.py` | Interface Streamlit, chargement des données et graphiques |
| `indicateurs.py` | Calculs purs (indicateurs techniques, risque, simulateur, statut du marché) |
| `tests/` | Tests unitaires des calculs |

Le panneau temps réel est un `st.fragment` qui se recharge seul, sans relancer toute la page. Les données sont mises en cache et partagées entre les visiteurs : 20 s pour les cotations, 5 min pour l'historique, 1 h pour les fondamentaux. Cela limite les appels à Yahoo Finance.

## Données et limites

Les données proviennent de Yahoo Finance via `yfinance`. Leur disponibilité, leur exactitude et leur délai ne sont pas garantis. Certaines places de cotation sont légèrement différées, et Yahoo peut limiter le nombre de requêtes. Le statut du marché ne tient pas compte des jours fériés américains.

Ce projet est pédagogique et ne constitue pas un conseil en investissement. Il n'est affilié à aucune des entreprises présentées, ni à Yahoo, ni à Streamlit.

## Feuille de route

- [x] Évolution du chiffre d'affaires, de la marge opérationnelle et des résultats
- [x] Indicateurs de valorisation
- [x] Export CSV
- [x] Simulateur de versements périodiques
- [x] Tests automatisés
- [ ] Flux en continu (WebSocket) à la place de l'actualisation périodique
- [ ] Alertes par e-mail ou Telegram
- [ ] Calendrier des publications de résultats

## Licence

Licence MIT. Voir le fichier LICENSE.
