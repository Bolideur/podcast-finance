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
- Les scripts des **deux** épisodes précédents (`docs/episodes/*.txt`) : tout ce qu'ils contiennent, Erwan le sait déjà.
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
- **Si `erreurs` signale une source en panne, ou si `actus` n'a presque que de la crypto** (fréquent : CNBC, Les Échos et Boursorama refusent souvent leurs flux) : lis les titres du jour sur
  `https://www.lesechos.fr/finance-marches`, `https://www.boursorama.com/bourse/actualites/` et `https://www.cnbc.com/markets/`.
- Si `browse` renvoie `blocked` ou `challenge_failed`, passe à la suite sans insister.
- Un chiffre lu sur ces pages peut être cité : dis d'où il vient.

## 2c. Vues institutionnelles
- Lis `context/vues_institutionnelles.md` (BlackRock 2027). Sers-t'en pour mettre un mouvement en perspective
  (« ça va dans le sens de BlackRock, qui… » ou « à rebours de… »), au plus deux fois par épisode, sans tout réciter.
- Le lundi : cherche le dernier « Weekly Commentary » de BlackRock (recherche web ou navigateur). Si une vue a changé,
  mets à jour le fichier (date et source) et parle du changement à l'antenne.

## 3. Choisir les sujets, avant d'écrire
Erwan écoute tous les jours : il sait déjà ce qui a été dit. L'épisode raconte **ce qui a changé**, pas l'état de tous les marchés.

1. Liste les candidats : mouvements de prix, entreprises, actus, événements à venir, `ranges_a_annoncer`.
2. Garde un candidat seulement s'il a une bonne raison d'être entendu ce matin :
   - il est nouveau depuis le dernier épisode (annonce, niveau franchi, changement de sens) ;
   - il sort de l'ordinaire (range cassé, plus haut ou plus bas d'un an, mouvement bien plus fort que d'habitude) ;
   - il va peser dans les prochains jours (événement daté).
   « Ça n'a presque pas bougé » et « c'est toujours pareil » ne sont pas des sujets.
3. Classe-les : **3 histoires au plus**, développées (ce qui s'est passé, pourquoi, ce que ça change), **6 brèves au plus**, d'une ou deux répliques. Le reste n'est pas dit.
4. **Regroupe par cause, pas par marché** : si l'Iran fait bouger le pétrole, l'or et le bitcoin, raconte l'Iran une fois, avec ses trois effets.

Ordre et contenu des rubriques. BTC, bourses US et bourses Europe passent chaque jour de séance ; les autres sautent, sans le dire, s'il n'y a rien à raconter.
1. Accroche : Vivienne salue Erwan, donne la date, puis les 2 ou 3 histoires du jour en une phrase chacune, sans chiffre.
2. BTC (priorité) : le prix, ce qui a changé, le niveau à surveiller, l'actu crypto qui compte.
   Moyennes mobiles, haut et bas 30 jours, funding, open interest, DVOL : **deux au plus par épisode**, et seulement ceux qui ont nettement changé.
3. ETH : deux ou trois répliques, sur ce qui le distingue du BTC.
4. Matières premières et commerce mondial : **un ou deux thèmes**, ceux du jour, parmi énergie, refuges, industrie et Chine, alimentaire, fret et devises.
   Dire ce que le mouvement raconte (tension géopolitique, demande chinoise, inflation, climat). Prix en euros quand ils existent (`dernier_eur`, `eur_par_tonne`).
5. Marchés porteurs : les `rotations` et leur moteur. Le classement (5 premiers, 3 derniers de `marches_porteurs.classement`) seulement le lundi.
6. Polymarket : deux probabilités au plus, celles qui ont bougé d'au moins cinq points ou qui éclairent une histoire du jour. À glisser dans cette histoire plutôt qu'en rubrique.
7. Bourses US : à 11 h Wall Street est fermée. Clôture de la dernière séance (`date_derniere_seance`), ce que disent les futures, le VIX s'il bouge.
8. Bourses Europe : séance en cours si `seance_du_jour` est vrai, sinon dernière clôture.
   **Entreprises, dans les rubriques 7 et 8** (`valeurs_phares`) : un vrai temps fort, 2 ou 3 sociétés **racontées** par indice (ce qui s'est passé, pourquoi, ce que ça change),
   choisies parmi les plus fortes variations, les poids lourds et les `resultats_a_venir`. Jamais une suite de noms avec leurs variations.
   Un mouvement sans raison connue ne se raconte pas, sauf s'il est spectaculaire, et on dit alors qu'on ne sait pas.
9. Conclusion : les 2 ou 3 événements ou niveaux à surveiller. Pas de résumé de l'épisode.

## 3b. Les ranges
Un range, c'est l'amplitude d'une journée (ou d'une semaine) **normale** pour l'actif. Le prix qui en sort est une information, pas le range lui-même.
- Ne dis que ceux de `ranges_a_annoncer`, une seule fois chacun ; `horizon` précise si c'est la journée ou la semaine. Ignore les autres champs `ranges` et `bilan_ranges` du fichier : la sélection est déjà faite.
- Une phrase, là où l'on parle de l'actif, avec des bornes arrondies large et leur sens. Pour l'esprit, pas à recopier :
  « Entre quarante-trois et quarante-sept mille cinq cents dollars, c'est une journée normale. En dessous, on casse le creux de jeudi. »
  « Cet après-midi, tout ce qui se passe entre sept mille deux cent trente et sept mille quatre cent soixante-dix points, c'est du bruit. »
- Si `raison` signale un range cassé ou un prix proche du bord, commence par ça : « Le Brent a fait hier un mouvement qu'on ne voit pas tous les jours… ».
- Le blé y est déjà converti en euros la tonne.
- Pas de rubrique de bilan, pas de question « Son range ? », pas deux fois la même tournure dans l'épisode.

## 3c. Écrire `data/script.txt`
Texte brut en français, lu par deux voix de synthèse. Pas de Markdown, pas de listes, pas d'emoji, pas de titres.

**Format dialogue obligatoire** : deux animateurs qui se parlent et parlent à Erwan.
Chaque réplique commence par `VIVIENNE :` ou `RÉMY :` en début de ligne.
**Une ligne vide entre deux sujets** : elle devient une courte pause dans l'audio. La réplique qui suit nomme le nouveau sujet, pour qu'on raccroche même après un moment d'inattention.
- Vivienne mène l'émission, mais elle ne sert pas à dire « et ensuite ? ». Elle apporte une info, un doute, une conséquence concrète pour un Français, ou reformule simplement.
  Une de ses répliques sur cinq, au plus, est une question de quelques mots.
- Rémy est l'analyste : il explique les chiffres et le « pourquoi ». Ses répliques font 2 à 5 phrases et portent une idée complète, plutôt que trois bouts coupés par des relances.
- Jamais plus de 2 chiffres dans une même réplique.

**Naturel avant tout** (comme une vraie conversation de radio, pas une lecture de rapport) :
- Langue parlée : « bon », « alors », « en fait », « tu vois », réactions brèves (« Ah oui, quand même. »), sans en abuser.
- Transitions vivantes, avec un lien logique quand il existe (« Et justement, ce dollar fort, on le retrouve sur l'or… »). Pas de « Et le cuivre ? », « Et tout en bas ? » à la chaîne.
- Ponctuation au service de la voix : virgules pour les respirations, points de suspension pour une hésitation, phrases courtes.
- Tutoyer Erwan. Pas de formule figée répétée d'un jour à l'autre.

**Pas de redite** :
- Dans l'épisode : un chiffre, une info, une explication ne se disent qu'une fois.
- D'un jour à l'autre : un sujet des deux derniers scripts ne revient que s'il a évolué, et on ne raconte que l'évolution. Ne pas réexpliquer une notion déjà expliquée (le DVOL, pourquoi l'or souffre quand les taux montent).

**Chiffres** :
- Un chiffre doit servir une idée (« le CAC recule de un pour cent, plombé par le luxe »), sinon on le laisse de côté.
- Arrondis à l'oral, et l'ordre de grandeur quand il suffit : « près de trois pour cent », « un peu plus de la moitié ».
  Écrire « pour cent », « dollars », « euros » en toutes lettres, jamais `%`, `$`, `€`.

**Autres règles** :
- **Durée selon l'actualité** : un jour ordinaire tient en 2 000 mots environ (10 à 11 min), un jour calme en 1 300 (7 min). Jusqu'à 3 000 mots (16 min) seulement si l'actualité le justifie. Ne pas remplir.
- Week-end ou jour férié : pas de séance actions, ne pas inventer de variation du jour ; dire « clôture de vendredi ».
- Aucun conseil d'achat ou de vente. Des niveaux et des scénarios, pas des recommandations.

## 3d. Relire
```bash
python -m podcast.check
```
Corrige chaque alerte, puis relance une fois. S'il en reste une qui a une bonne raison d'être, publie quand même.
Relis ensuite chaque réplique : si on la supprime et qu'Erwan ne perd rien, supprime-la.

## 4. Publier
```bash
python -m podcast.publish
git add docs data context
git commit -m "épisode du $(date +%F)"
git push origin HEAD:main
```
Vérifie que la commande `publish` affiche le chemin du MP3. En cas d'échec, ne pousse rien et explique l'erreur.
