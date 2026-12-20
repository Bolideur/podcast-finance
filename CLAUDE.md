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
   blé/maïs/colza Euronext (MATIF) lus sur live.euronext.com via le navigateur PlaywrightMCP, plus CBOT converti en €/tonne.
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
   Range jour/semaine. Entreprises : top/flop et poids lourds parmi les 30 plus grosses du S&P 500, résultats de la semaine.
7. **Bourses Europe** : CAC 40, DAX, Euro Stoxx 50 (séance en cours à 11h). Range jour/semaine.
   Entreprises : top/flop et poids lourds des 40 valeurs du CAC 40, résultats de la semaine.
8. **Agenda** : événements macro du jour/semaine si dispo.
9. **Bilan des ranges** : comparaison des ranges annoncés la veille avec le réel.

Règles éditoriales :
- Durée **variable** selon la quantité d'infos pertinentes : court si marché calme, ~20 min max si chargé.
- Pas de redite : le script de la veille est fourni au LLM. Il ne rappelle un sujet précédent que s'il a évolué ou reste pertinent.
- Format dialogue à deux voix (Vivienne mène, Rémy analyse), ton conversationnel le plus naturel possible, chiffres arrondis à l'oral. Pas de conseil d'investissement.

## Critères de réussite
- Un nouvel épisode apparaît dans l'appli podcast chaque jour avant 11h00 Paris, sans action manuelle.
- Le MP3 se lit en voiture (Android Auto / CarPlay) avec titre et date.
- Chaque chiffre cité vient des données récupérées le jour même (pas inventé par le LLM).
- Les ranges jour/semaine sont annoncés pour BTC, ETH, S&P 500, Nasdaq 100, CAC 40, DAX, or, Brent, cuivre, blé.
- Si une source de données tombe, l'épisode sort quand même et le dit.
- Coût de fonctionnement : 0 € en plus de l'abonnement Claude (voix dans le quota gratuit Google).

## Contraintes
- Exécution : **tâche planifiée Claude Code** (cloud, abonnement Claude d'Erwan, aucune clé API payante).
  Cron `CRON_TZ=Europe/Paris` vers 10h05, nouvelle session à chaque déclenchement, sur ce repo.
  La session : 1) lance `python -m podcast.collect` (données -> `data/today.json`), 2) rédige elle-même le script parlé
  en suivant `prompts/episode.md`, 3) lance `python -m podcast.publish` (voix + flux), 4) commit et push.
  Consomme le quota de l'abonnement (une session par jour).
- Données : sources gratuites sans compte. L'environnement cloud doit autoriser leurs domaines (réseau).
  Binance et Bybit bloquent certaines IP (US) : prévoir OKX / Deribit / Coinbase / Kraken.
  Indices via Yahoo Finance (`yfinance`). Polymarket via l'API publique Gamma. Actus via RSS.
- Rédaction : la session Claude elle-même (pas d'appel API). Elle complète par recherche web et par le navigateur PlaywrightMCP (MATIF, sources bloquées), voir `prompts/episode.md` étape 2b.
- Voix : Google Cloud Text-to-Speech Chirp 3 HD (`fr-FR-Chirp3-HD-Aoede` pour Vivienne, `fr-FR-Chirp3-HD-Charon` pour Rémy), quota gratuit 1 M caractères/mois (~465 000 utilisés).
  Clé en secret réseau de l'environnement (hôte `texttospeech.googleapis.com`, en-tête `X-Goog-Api-Key`). Repli automatique sur `edge-tts` si Google échoue.
  Pas d'imitation de voix de personnes réelles.
- Hébergement du flux et des MP3 : GitHub Pages sur repo **public** (choix d'Erwan). Aucun secret nécessaire.
- Python 3.12+, minimum de dépendances.
- Les épisodes de plus de 30 jours sont supprimés du flux et du repo (taille du repo).

## Hors scope (V0)
- Analyse détaillée des altcoins (seulement mention si mouvement majeur).
- Alertes de prix, notifications, trading, conseils d'achat/vente.
- Voix premium payante, musique/jingles.
- Interface web, dashboard.
- Données payantes ou nécessitant un compte.
- Clé API Anthropic payante.
- Autre langue que le français.

## Commandes
- Installer : `python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt`
- Vérifier (tests) : `pytest -q`
- Réparer : relancer un test précis `pytest -q tests/test_x.py::test_nom`, lire le log du workflow (`Actions` sur GitHub)
- Collecter les données : `python -m podcast.collect` (écrit `data/today.json`)
- Publier un épisode à partir de `data/script.txt` : `python -m podcast.publish`
- Build/publication : tâche planifiée Claude Code quotidienne (voir `prompts/episode.md`), publie dans `docs/`
