# Podcast finance quotidien — plan d'implémentation V0

**But :** générer chaque jour avant 11h00 (Paris) un épisode audio français sur le BTC, l'ETH, les matières premières, Polymarket et les bourses US/Europe, publié dans un flux podcast RSS.

**Architecture :** une tâche planifiée Claude Code (abonnement, pas d'API) ouvre chaque jour une session sur le repo. Python collecte les données dans `data/today.json` ; la session rédige le script en suivant `prompts/episode.md` ; Python le lit avec `edge-tts` et régénère `feed.xml`. Les MP3 et le flux sont servis par GitHub Pages depuis `docs/`.

**Stack :** Python 3.12, `requests`, `yfinance`, `feedparser`, `edge-tts`, `pytest`. Tâche planifiée Claude Code.

**Specs :** `CLAUDE.md`.

## Contraintes globales
- Heure cible : épisode publié avant 11:00 Europe/Paris, tous les jours (week-end : crypto + bilan, pas de séance actions).
- Chaque chiffre du script vient de `data/today.json`. `prompts/episode.md` l'impose.
- Une source en échec ne bloque pas l'épisode : la fonction renvoie `None`, le script le signale à l'oral.
- Aucune clé API payante. Aucun secret dans le repo.
- Épisodes de plus de 30 jours supprimés.

## Points de vigilance (testés dans les tâches)
1. Heure d'été/hiver : gérée par `CRON_TZ=Europe/Paris` ; `publish` refuse de republier un épisode du jour déjà présent (tâche 7).
2. Source indisponible ou réponse vide : l'épisode sort quand même (tâches 2, 3, 4, 5).
3. Week-end / jour férié : pas de séance, ne pas inventer une variation du jour (tâche 3).
4. Texte long pour `edge-tts` : découpage en morceaux, MP3 unique (tâche 6).
5. Caractères spéciaux (`&`, `<`) dans les titres : RSS valide (tâche 7).

## Arborescence
```
podcast/
  crypto.py       # BTC/ETH spot + futures (OKX, Deribit)
  commodities.py  # or, pétrole, céréales (+ €)
  sectors.py      # marchés porteurs (secteurs, thèmes, zones)
  markets.py      # indices via yfinance
  polymarket.py   # API Gamma
  news.py         # flux RSS
  ranges.py       # ranges jour/semaine
  tts.py          # edge-tts -> MP3
  feed.py         # feed.xml + purge 30 jours
  collect.py      # toutes les sources -> data/today.json
  publish.py      # data/script.txt -> MP3 + feed
prompts/episode.md  # consignes de rédaction pour la session Claude
tests/
docs/             # GitHub Pages : feed.xml, episodes/*.mp3, episodes/*.txt
requirements.txt
```

## Tâches

### 0. Scaffold et choix d'hébergement
- Créer le repo GitHub, `requirements.txt`, `pytest` qui tourne à vide, commandes dans `CLAUDE.md`.
- **Vérif :** `pip install -r requirements.txt && pytest` passe (0 test).

### 1. Ranges — `podcast/ranges.py`
- `compute_ranges(df: pandas.DataFrame) -> dict` (colonnes `high`, `low`, `close`, quotidien) renvoie `{"day": (low, high), "week": (low, high), "atr14": float}`.
  Range jour = dernier close ± ATR14 ; semaine = ± ATR14 × √5 (actions) ou √7 (crypto, paramètre `days_per_week`).
- `check_ranges(previous: dict, actual_high: float, actual_low: float) -> str` : `"dans le range"`, `"cassé à la hausse"`, `"cassé à la baisse"`.
- **Vérif :** tests sur un DataFrame synthétique (ATR connu), et les trois cas de `check_ranges`.

### 2. BTC et ETH — `podcast/crypto.py`
- `get_crypto(asset: str) -> dict | None` avec `asset` dans `{"BTC", "ETH"}` : prix, variation 24h/7j, plus haut/bas 30j, MM50/MM200, funding et open interest (OKX public), DVOL (Deribit public), historique quotidien 200j pour `compute_ranges`.
- Chaque sous-appel en échec met sa clé à `None` sans lever d'exception.
- **Vérif :** test avec réponses HTTP simulées (dont une 451/timeout) ; un appel réel lancé à la main depuis le runner GitHub (`workflow_dispatch`) pour confirmer que les API répondent depuis les US.

### 3. Indices — `podcast/markets.py`
- `get_markets() -> dict` pour `^GSPC`, `^NDX`, `^VIX`, `ES=F`, `NQ=F`, `^FCHI`, `^GDAXI`, `^STOXX50E` : dernier cours, variation vs clôture précédente, date de la dernière séance, ranges (tâche 1).
- Si la dernière séance n'est pas aujourd'hui, `"seance_du_jour": False` (le script dira « clôture de vendredi »).
- **Vérif :** test avec données `yfinance` simulées un samedi ; test avec un ticker vide.

### 3b. Matières premières — `podcast/commodities.py`
- `BASKET: dict[str, list[tuple[str, str]]]` : thème -> (ticker Yahoo, nom parlé).
  Énergie `BZ=F CL=F TTF=F NG=F HO=F` ; refuges `GC=F SI=F` ; industrie `HG=F ALI=F TIO=F` ;
  alimentaire `ZW=F ZC=F ZS=F ZR=F SB=F KC=F CC=F` ; fret/devises `BDRY DX-Y.NYB EURUSD=X CNY=X ^TNX`.
- `get_commodities() -> dict` (via `markets.py`) : par thème, cours, variation jour/semaine/mois, prix en €, céréales en €/t.
- Ticker vide ou introuvable (`TTF=F`, `ALI=F`, `TIO=F` à vérifier) : retiré sans planter, signalé dans le log.
- Euronext MATIF (blé `EBM`, maïs `EMA`, colza `ECO`) : tester une source gratuite ; à défaut CBOT converti, noté dans `CLAUDE.md`.
- Ranges jour/semaine pour or, Brent, cuivre, blé.
- **Vérif :** test de conversion €/t (boisseau de blé = 27,2155 kg) ; test avec un ticker vide ; un appel réel liste les tickers qui répondent.

### 3c. Marchés porteurs — `podcast/sectors.py`
- `UNIVERSE: dict[str, tuple[str, str]]` : ticker -> (famille, nom parlé). Familles `secteur`, `thème`, `zone`.
  Secteurs US : `XLK XLV XLI XLE XLF XLY XLP XLB XLRE XLU XLC`. Secteurs EU : ETF iShares Stoxx Europe 600 (Xetra), tickers à confirmer.
  Thèmes : `SMH AIQ SKYY CIBR BOTZ UFO ITA URA ICLN TAN LIT REMX GDX COPX PAVE PHO XBI IHI MOO BOAT JETS XHB KRE FINX WGMI`
  + défense européenne et luxe européen (ETF UCITS, tickers à confirmer).
  Zones : `KWEB INDA EWJ EEM IWM`.
- `rank_sectors(prices: dict[str, pandas.Series], benchmark: pandas.Series) -> list[dict]` : performance relative 1s/1m/3m, score = moyenne, tri décroissant.
- `rotation(today: list[dict], yesterday: list[dict] | None) -> list[str]` : segments entrés ou sortis du top 5.
- Le script parlé ne cite que le top 5, le flop 3 et les rotations ; le reste n'est pas lu.
- **Vérif :** test de classement sur séries synthétiques ; test de rotation ; ticker manquant ignoré ; appel réel qui liste les tickers valides.

### 4. Polymarket et actus — `podcast/polymarket.py`, `podcast/news.py`
- `get_polymarket(keywords: list[str]) -> list[dict]` : marchés actifs dont le titre contient un mot-clé (`bitcoin`, `fed`, `ecb`, `recession`, `inflation`), probabilité et variation 24h, top 8 par volume.
- `get_news(feeds: list[str], since_hours: int = 24) -> list[dict]` : titre, source, date, résumé court ; dédoublonnage par titre.
- **Vérif :** tests sur JSON/XML d'exemple enregistrés dans `tests/fixtures/` ; flux injoignable -> liste vide.

### 5. Collecte et consignes — `podcast/collect.py`, `prompts/episode.md`
- `collect(today: date) -> dict` : appelle toutes les sources, ajoute ranges, secteurs, bilan des ranges de la veille (`data/ranges_history.json`), écrit `data/today.json`. Une source en échec = clé `None` + entrée dans `"erreurs"`.
- `prompts/episode.md` : ordre des rubriques du `CLAUDE.md`, ton radio, pas de conseil, chiffres uniquement depuis `data/today.json`, durée selon l'actu (1 300 à 3 000 mots), lire le script de la veille (`docs/episodes/*.txt` le plus récent) pour éviter les redites, actus complétables par recherche web, écrire dans `data/script.txt`.
- **Vérif :** test `collect` avec toutes les sources simulées (dont une en échec) -> JSON complet ; essai réel : une session suit `prompts/episode.md` et produit un script relu à la main.

### 6. Voix — `podcast/tts.py`
- `synthesize(text: str, out_path: Path, voice: str = "fr-FR-HenriNeural") -> float` (durée en secondes).
  Découpage par paragraphes en morceaux de moins de 3 000 caractères, concaténation en un MP3.
- **Vérif :** test sur un texte de 10 000 caractères -> un seul fichier MP3 lisible ; écoute d'un extrait.

### 7. Flux et publication — `podcast/feed.py`, `podcast/publish.py`
- `build_feed(episodes_dir: Path, base_url: str) -> str` : RSS 2.0 + balises iTunes, un `<item>` par MP3 (titre « Point marché du JJ/MM/AAAA », `enclosure` avec taille, `pubDate`). Échappe le XML.
- `prune(episodes_dir: Path, keep_days: int = 30) -> None`.
- `publish(today: date) -> Path` : refuse si l'épisode du jour existe déjà ; lit `data/script.txt` -> `synthesize` -> `docs/episodes/AAAA-MM-JJ.mp3` + `.txt` -> `prune` -> `docs/feed.xml`.
- **Vérif :** `build_feed` produit un XML valide avec un titre contenant `&` ; `publish` refuse un doublon ; `publish` de bout en bout avec TTS simulé.

### 8. Automatisation — tâche planifiée Claude Code
- Vérifier que l'environnement cloud autorise les domaines des sources et d'`edge-tts` (`speech.platform.bing.com`).
- Erwan passe le repo en public et active GitHub Pages sur `docs/` (branche `main`).
- Créer la tâche planifiée : `CRON_TZ=Europe/Paris 5 10 * * *`, nouvelle session à chaque déclenchement, consigne : suivre `prompts/episode.md` puis pousser sur `main`.
- **Vérif :** lancement manuel -> épisode visible sur l'URL Pages ; `feed.xml` validé ; abonnement dans l'appli podcast d'Erwan, lecture via Android Auto.

### 9. Rodage
- Laisser tourner 3 jours, relire les scripts, ajuster le prompt.
- **Vérif :** 3 épisodes consécutifs publiés avant 11h00, aucun chiffre non sourcé repéré.
