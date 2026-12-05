Suivi des entreprises de l’IA et des semi-conducteurs
Un tableau de bord open source développé avec Streamlit pour suivre quatre entreprises cotées qui jouent un rôle important dans le calcul lié à l’intelligence artificielle et les infrastructures de centres de données :
NVIDIA (NVDA)
TSMC (TSM)
Broadcom (AVGO)
Arista Networks (ANET)
Fonctionnalités
Affichage du dernier cours disponible et de sa variation journalière
Comparaison des performances historiques, avec une base 100 au début de la période
Présentation d’informations générales sur chaque entreprise
Sélection de plusieurs périodes historiques
Mise en cache des requêtes pour limiter les appels répétés
Lancer le projet sur son ordinateur
Installer Python 3.10 ou une version plus récente.
Cloner ce dépôt ou télécharger ses fichiers.
Ouvrir un terminal dans le dossier du projet.
Créer et activer un environnement virtuel :
macOS / Linux
Windows
Installer les dépendances :
Démarrer le tableau de bord :
Données et limites
Les données de marché et les informations sur les entreprises sont récupérées avec yfinance, qui accède aux données de Yahoo Finance. Leur disponibilité, leur exactitude, leur délai de mise à jour et leur couverture ne sont pas garantis. Certains champs peuvent être absents et certaines données peuvent être retardées.
Ce projet est pédagogique et ne constitue pas un conseil en investissement. Il n’est affilié ni à NVIDIA, ni à TSMC, ni à Broadcom, ni à Arista Networks, ni à Yahoo, ni à Streamlit.
Feuille de route
[ ] Ajouter l’évolution du chiffre d’affaires, de la marge opérationnelle et des résultats
[ ] Ajouter des indicateurs de valorisation avec définitions et dates de référence
[ ] Ajouter l’export des données au format CSV
[ ] Ajouter un simulateur de versements périodiques
[ ] Ajouter des tests automatisés et des contrôles de qualité des données
Licence
Licence MIT. Voir le fichier LICENSE.
