# Podcast finance quotidien — specs V0

## Problème
Erwan veut un point marché complet (crypto, BTC en priorité, et bourses US/Europe) sans lire d'écran.
Il l'écoute en voiture, sur un trajet de 20-25 min par jour.

## Pour qui
Un seul auditeur : Erwan. Français. Écoute via une appli podcast (Android Auto / CarPlay).

## Ce que fait le V0
Chaque jour, un épisode audio en français est disponible à **11h00 heure de Paris** dans un flux podcast RSS personnel.

Contenu, dans cet ordre :
1. **BTC** (priorité)
   - Prix, variation 24h / 7j, localisation du prix : supports/résistances, plus haut/plus bas récents, moyennes mobiles.
   - Futures : funding rate, open interest, base/premium, liquidations si dispo.
   - Range attendu du jour et de la semaine (volatilité réalisée, ATR, DVOL Deribit).
   - Actus crypto marquantes (RSS).
2. **ETH** : prix, variations, localisation du prix, funding/OI, range jour/semaine (version plus courte que le BTC).
3. **Matières premières et commerce mondial** : lecture par thème, pas une liste de cours. Chaque thème dit ce que ça raconte (demande chinoise, tensions géopolitiques, inflation, appétit pour le risque).
   - Énergie : Brent, WTI, gaz européen TTF, gaz US, fioul/diesel (heating oil).
   - Refuges : or, argent.
   - Industrie / Chine : cuivre, aluminium, minerai de fer.
   - Alimentaire / mer Noire et climat : blé, maïs, soja, riz, sucre, café, cacao.
   - Fret et devises du commerce : Baltic Dry (via ETF `BDRY`), dollar index, EUR/USD, USD/CNY, taux US 10 ans.
   Version française/européenne : prix en euros (conversion EUR/USD), TTF et Brent comme références européennes,
   blé/maïs/colza Euronext (MATIF) si une source gratuite fiable existe, sinon CBOT converti en €/tonne.
   Range jour/semaine pour or, Brent, cuivre, blé.
4. **Marchés porteurs** : on suit un large univers de segments, pas seulement les 11 secteurs classiques, puis on ne parle que des plus pertinents du moment.
   - Secteurs classiques US et Europe (tech, santé, industrie, énergie, finance, consommation, matériaux, immobilier, services publics…).
   - Thématiques : IA, semi-conducteurs, cloud/data centers, cybersécurité, robotique, spatial, défense US et européenne,
     nucléaire/uranium, énergies propres, solaire, batteries/lithium, terres rares, mines d'or et de cuivre, infrastructures, eau,
     biotech, medtech, agriculture, transport maritime, aérien, immobilier résidentiel, banques régionales, fintech, mineurs crypto, luxe.
   - Zones : Chine tech, Inde, Japon, émergents, petites capitalisations US.
   Classement par performance relative à l'indice sur 1 semaine, 1 mois et 3 mois, avec le volume.
   On annonce les plus forts, les plus faibles et les rotations depuis la veille, et on explique leur moteur (actu, politique, cycle) quand les actus le permettent.
5. **Polymarket** : probabilités des marchés pertinents (prix BTC, Fed/BCE, macro) et variation 24h.
6. **Bourses US** : S&P 500, Nasdaq 100, VIX. À 11h Wall Street est fermée : clôture de la veille + futures (ES, NQ).
   Range jour/semaine.
7. **Bourses Europe** : CAC 40, DAX, Euro Stoxx 50 (séance en cours à 11h). Range jour/semaine.
8. **Agenda** : événements macro du jour/semaine si dispo.
9. **Bilan des ranges** : comparaison des ranges annoncés la veille avec le réel.

Règles éditoriales :
- Durée **variable** selon la quantité d'infos pertinentes : court si marché calme, ~20 min max si chargé.
- Pas de redite : le script de la veille est fourni au LLM. Il ne rappelle un sujet précédent que s'il a évolué ou reste pertinent.
- Ton radio, phrases courtes, chiffres arrondis à l'oral. Pas de conseil d'investissement.

## Critères de réussite
- Un nouvel épisode apparaît dans l'appli podcast chaque jour avant 11h00 Paris, sans action manuelle.
- Le MP3 se lit en voiture (Android Auto / CarPlay) avec titre et date.
- Chaque chiffre cité vient des données récupérées le jour même (pas inventé par le LLM).
- Les ranges jour/semaine sont annoncés pour BTC, ETH, S&P 500, Nasdaq 100, CAC 40, DAX, or, Brent, cuivre, blé.
- Si une source de données tombe, l'épisode sort quand même et le dit.
- Coût de fonctionnement < 1 €/jour.

## Contraintes
- Exécution : GitHub Actions (cron). Le cron est en UTC et peut avoir 10-20 min de retard :
  deux déclenchements (08:40 et 09:40 UTC), le script ne génère que si l'heure de Paris est 10h (gère l'heure d'été).
- Données : sources gratuites sans compte si possible. Les runners GitHub sont aux US :
  Binance et Bybit bloquent les IP US, prévoir OKX / Deribit / Coinbase / Kraken.
  Indices via Yahoo Finance (`yfinance`). Polymarket via l'API publique Gamma. Actus via RSS.
- Rédaction : API Claude (clé `ANTHROPIC_API_KEY` en secret GitHub).
- Voix : `edge-tts`, voix neuronale française gratuite.
- Hébergement du flux et des MP3 : GitHub Pages sur repo **public** (choix d'Erwan). Aucun secret dans le code.
- Python 3.12+, minimum de dépendances.
- Les épisodes de plus de 30 jours sont supprimés du flux et du repo (taille du repo).

## Hors scope (V0)
- Analyse détaillée des altcoins (seulement mention si mouvement majeur).
- Alertes de prix, notifications, trading, conseils d'achat/vente.
- Voix premium payante, musique/jingles.
- Interface web, dashboard.
- Données payantes ou nécessitant un compte (hors clé Claude).
- Autre langue que le français.

## Commandes
- Installer : `python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt`
- Vérifier (tests) : `pytest -q`
- Réparer : relancer un test précis `pytest -q tests/test_x.py::test_nom`, lire le log du workflow (`Actions` sur GitHub)
- Lancer un épisode en local (forcé, ignore l'heure) : `ANTHROPIC_API_KEY=... python -m podcast.main --force`
- Build/publication : workflow `.github/workflows/daily.yml` (cron + lancement manuel), publie dans `docs/`
