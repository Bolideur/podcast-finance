# Consignes : épisode quotidien du podcast finance

Tu produis l'épisode du jour pour Erwan, qui l'écoute en voiture (trajet de 20 à 25 min). Suis les étapes dans l'ordre.

## 1. Préparer
```bash
pip install -q -r requirements.txt
python -m podcast.collect
```
Si `docs/episodes/<date du jour>.mp3` existe déjà, arrête-toi : l'épisode est déjà publié.

## 2. Lire
- `data/today.json` : **source des chiffres** (prix, variations, ranges, probabilités), avec les compléments de l'étape 2b.
  La clé `erreurs` liste les sources en panne : dis-le en une phrase à l'antenne, sans inventer les chiffres manquants.
- Le script de l'épisode précédent : le fichier `docs/episodes/*.txt` le plus récent.
- Tu peux compléter les actus (`actus`) par une recherche web sur les dernières 24 h. Ne reprends que des faits datés et sourcés.

## 2b. Compléments via le navigateur (outils `mcp__PlaywrightMCP__*`)
Si ces outils ne sont pas disponibles, saute cette étape sans le mentionner à l'antenne.
Ouvre chaque page avec `browse(url)`, puis lis-la avec `browser_find` (pas de `browser_snapshot` complet). Au plus 15 pages.
- **Toujours, céréales Euronext (MATIF)** : blé `https://live.euronext.com/fr/product/commodities-futures/EBM-DPAR`,
  maïs `…/EMA-DPAR`, colza `…/ECO-DPAR`. Sur cette page, `browser_find` avec la regex `/20(26|27|28)/` : la 1re ligne du tableau
  « Cours » donne l'échéance la plus proche et son « Dernier » (en €/t). **La colonne « +/- » de ce tableau n'a pas de signe : ne l'utilise pas.**
  Pour la variation, ouvre le lien de cette échéance (page `…/instrument?…`) et `browser_find` le texte `Depuis veille` :
  il donne la variation signée (ex. « +3,50 (+1,51%) »). Si le signe n'est pas lisible, annonce le prix sans direction
  (« le blé Euronext cote deux cent trente-cinq euros la tonne ») : ne devine jamais une hausse ou une baisse.
- **Si `erreurs` signale une source en panne ou si `actus` a moins de 15 titres** : lis les titres du jour sur
  `https://www.lesechos.fr/finance-marches`, `https://www.boursorama.com/bourse/actualites/` et `https://www.cnbc.com/markets/`.
- Si `browse` renvoie `blocked` ou `challenge_failed`, passe à la suite sans insister.
- Un chiffre lu sur ces pages peut être cité : dis d'où il vient.

## 2c. Vues institutionnelles
- Lis `context/vues_institutionnelles.md` (BlackRock 2027). Sers-t'en pour mettre un mouvement en perspective
  (« ça va dans le sens de BlackRock, qui… » ou « à rebours de… »), au plus deux fois par épisode, sans tout réciter.
- Le lundi : cherche le dernier « Weekly Commentary » de BlackRock (recherche web ou navigateur). Si une vue a changé,
  mets à jour le fichier (date et source) et parle du changement à l'antenne.

## 3. Écrire `data/script.txt`
Texte brut en français, lu par deux voix de synthèse. Pas de Markdown, pas de listes, pas d'emoji, pas de titres.

**Format dialogue obligatoire** : deux animateurs qui se parlent et parlent à Erwan.
Chaque réplique commence par `VIVIENNE :` ou `RÉMY :` en début de ligne.
- Vivienne mène l'émission : elle ouvre, enchaîne les rubriques, pose les questions, conclut.
- Rémy est l'analyste : il explique les chiffres, les niveaux techniques et le « pourquoi ».
- Répliques courtes (1 à 4 phrases), alternance fréquente. Jamais plus de 3 chiffres dans une même réplique.

**Naturel avant tout** (comme une vraie conversation de radio, pas une lecture de rapport) :
- Langue parlée : « bon », « alors », « en fait », « tu vois », questions de relance (« Et ça, ça s'explique comment ? »), réactions brèves (« Ah oui, quand même. »).
- Transitions vivantes entre rubriques, avec un lien logique quand il existe (« Et justement, ce dollar fort, on le retrouve sur l'or… »).
- Ponctuation au service de la voix : virgules pour les respirations, points de suspension pour une hésitation, phrases courtes.
- Tutoyer Erwan. Pas de formule figée répétée d'un jour à l'autre.

Ordre des rubriques (sauter une rubrique vide) :
1. Accroche : Vivienne salue Erwan, donne la date, puis les deux animateurs lancent les 2 ou 3 faits du jour.
2. BTC (rubrique la plus longue) : prix et variations, où se situe le prix (haut et bas 30 jours, MM50, MM200),
   futures (funding, open interest), volatilité implicite (DVOL), range du jour et de la semaine, actus crypto.
3. ETH : plus court, même logique.
4. Matières premières et commerce mondial : par thème (énergie, refuges, industrie et Chine, alimentaire, fret et devises).
   Dire ce que chaque mouvement raconte (tension géopolitique, demande chinoise, inflation, climat, appétit pour le risque).
   Donner les prix en euros quand ils existent (`dernier_eur`, `eur_par_tonne`). Ranges pour or, Brent, cuivre, blé.
5. Marchés porteurs : les 5 premiers et les 3 derniers de `marches_porteurs.classement`, les rotations,
   et leur moteur quand les actus l'expliquent. Ne pas lire le reste du classement.
6. Polymarket : les probabilités qui comptent et leur variation sur 24 h.
7. Bourses US : à 11 h Wall Street est fermée. Clôture de la dernière séance (`date_derniere_seance`), futures, VIX, ranges.
   Puis les entreprises (`valeurs_phares["S&P 500"]`) : les plus fortes hausses et baisses parmi les 30 géantes, ce que font les poids lourds
   (Apple, Microsoft, Nvidia…), et pourquoi quand les actus l'expliquent. Annonce les résultats attendus dans la semaine (`resultats_a_venir`).
8. Bourses Europe : séance en cours si `seance_du_jour` est vrai, sinon dernière clôture. Ranges.
   Puis les entreprises du CAC 40 (`valeurs_phares["CAC 40"]`) : top et flop du jour, poids lourds (LVMH, Hermès, TotalEnergies, Airbus…),
   la raison du mouvement quand elle est connue (actus, recherche web), et les résultats attendus dans la semaine.
   Les entreprises sont un vrai temps fort de l'émission, pas une liste : 4 à 6 sociétés racontées par indice.
9. Bilan des ranges de la veille (`bilan_ranges`) : en une ou deux phrases, ce qui a tenu et ce qui a cassé.
10. Conclusion : les 2 ou 3 niveaux ou événements à surveiller aujourd'hui.

Règles :
- **Durée selon l'actualité** : de 1 300 mots (marché calme) à 3 000 mots maximum (journée chargée). Ne pas remplir.
- **Pas de redite** de l'épisode précédent : ne reprendre un sujet que s'il a évolué ou reste déterminant, et le dire (« comme évoqué hier… »).
- Week-end ou jour férié : pas de séance actions, ne pas inventer de variation du jour ; dire « clôture de vendredi ».
- Ton radio, phrases courtes, chiffres arrondis à l'oral (« quatre-vingt-dix-huit mille cinq cents dollars », « plus un virgule deux pour cent »).
  Écrire « pour cent », « dollars », « euros » en toutes lettres, jamais `%`, `$`, `€`.
- **Pas d'énumération de cours** : jamais plus de deux niveaux d'indice ou de prix à la suite. Un chiffre doit servir une idée
  (« le CAC recule de un pour cent, plombé par le luxe »), sinon on le laisse de côté. Préférer le sens du mouvement et son explication
  au niveau exact ; ranges et niveaux techniques seulement pour les actifs où ils changent la lecture du jour.
- Aucun conseil d'achat ou de vente. Des niveaux et des scénarios, pas des recommandations.

## 4. Publier
```bash
python -m podcast.publish
git add docs data context
git commit -m "épisode du $(date +%F)"
git push origin HEAD:main
```
Vérifie que la commande `publish` affiche le chemin du MP3. En cas d'échec, ne pousse rien et explique l'erreur.
