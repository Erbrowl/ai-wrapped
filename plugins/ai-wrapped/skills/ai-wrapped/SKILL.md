---
name: ai-wrapped
description: Génère un Wrapped de fin d'année de ton usage de Claude et des agents IA (story animée, posters à partager, vidéo pour Instagram) à partir de git, ccusage, T3 Code et des journaux Claude Code. À utiliser quand quelqu'un demande son AI Wrapped, son Claude Wrapped, son bilan de l'année avec Claude ou ses stats d'usage présentées comme un Wrapped.
---

# Dev Wrapped

Produit une page HTML autonome : une story au format téléphone qui défile seule, dans l'esprit des Wrapped de fin d'année (fond anthracite, ondes thermiques floues en haut et en bas, rubans irisés, titres larges colorés, compteur qui s'emballe, question puis réponse, objets flottants avant le statut, portail vers l'« espace de dev », compte à rebours, cartes holographiques à collectionner, vitesse lumière, récap final). N'y mets aucun logo de marque (ni Anthropic, ni Spotify, ni éditeur d'outil) : la page doit rester un bilan perso, pas une imitation d'un produit officiel. Le texte de la page est en français.

Le principe : **des stats qui claquent, pas des sujets**. On ne raconte jamais le contenu des conversations ni des commits. On montre des chiffres : tokens, sessions, commits, lignes, heures, séries, projets, modèles.

## Ce qu'il faut réunir

Demande seulement ce qui manque, en une fois :
1. **Le prénom** à afficher.
2. **Où sont les dépôts git** (dossiers locaux, ou dépôts GitHub) et **sous quelle identité git** la personne commite (e-mail, nom). Ajoute « Claude < » si l'app GitHub de Claude commite dans ses dépôts.
3. **Où tournent ses agents** (PC, devbox, serveur), pour la partie usage.

Toutes les sources sont facultatives : une carte sans données n'apparaît pas.

### 1. Commits git

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/collect_git.py --root ~/code --author moi@mail.com --author "Mon Nom" --year 2026 --out git.json
```

- `--root` cherche les dépôts jusqu'à 4 niveaux (dépôts nus compris), `--repo` en ajoute un précis.
- Dépôts seulement sur GitHub : clone-les en **dépôts nus complets** (`git clone --bare URL`) dans un dossier de travail, puis `--root` sur ce dossier. Un clone `--filter=blob:none` rend le calcul des lignes très lent.
- Le filtre d'auteur est appliqué par git lui-même, donc les forks de gros projets restent rapides.

### 2. Usage des agents

Sur **chaque machine** où tournent les agents :

```bash
npx -y ccusage@latest daily --json > usage-NOM_MACHINE.json
```

Puis passe chaque fichier avec `--usage`. Préviens la personne d'un piège courant : **Claude Code efface ses journaux locaux après 30 jours par défaut**. ccusage ne voit donc souvent que le dernier mois. Pour l'an prochain, conseille de mettre `"cleanupPeriodDays": 3650` dans `~/.claude/settings.json`.

Si un tableau de bord couvre une période plus longue (le panneau Usage de T3 Code sur 90 jours, la console Anthropic, etc.), demande une capture ou les chiffres, et écris-les dans `usage-manual.json`. Ses clés remplacent celles de ccusage :

```json
{
 "source": "T3 Code, 90 derniers jours",
 "start": "20 août", "end": "3 déc.",
 "total_tokens": 5120000000, "output_tokens": 31200000,
 "cache_share": 0.95, "cost_usd": 3100, "cache_savings_usd": 21000,
 "sessions": 635,
 "agents": [{"name": "Claude Code", "sessions": 520, "tokens": 4610000000}],
 "models": [{"name": "Opus 5.5", "tokens": 4150000000}]
}
```

Recopie les chiffres tels qu'ils sont affichés. N'en invente aucun : une clé inconnue reste absente.

### 2 bis. T3 Code et autres postes

T3 Code garde une base locale bien plus ancienne que les journaux de Claude Code, et un cache d'usage par jour et par modèle. Le plus simple est de faire extraire ces données par un agent qui tourne sur la machine :
- **Machine avec T3** : donne-lui le prompt de `${CLAUDE_PLUGIN_ROOT}/references/t3_prompt.md`. Il produit `t3-stats.json`, que tu passes avec `--t3` (option répétable, une par machine).
- **Autre poste** (PC pro, WSL, extension VS Code, devcontainers) : donne-lui `${CLAUDE_PLUGIN_ROOT}/references/machine_prompt.md`. Il fait l'inventaire, puis produit des fichiers `t3-stats-*.json`, `logs-*.json` et `usage-*.json`.

`compute_stats.py` **additionne** toutes les sources d'usage (`--usage` et l'usage contenu dans `--t3`). Ne passe donc jamais un export ccusage pour des journaux que le cache de T3 compte déjà : ce serait un doublon. Ne mélange pas non plus usage personnel et usage payé par l'employeur dans le calcul de rentabilité, sans le dire.

### 2 ter. Estimation sur 12 mois (facultatif)

Si la personne veut un chiffre sur l'année entière, estime les périodes sans données **selon l'abonnement en cours chaque mois**, sur 12 mois glissants jusqu'à aujourd'hui (rien au-delà) :
- l'abonnement de chaque période se lit sur les factures (Pro : 18 € HT, Max 5x : 90 € HT, Max 20x : environ le double) ;
- période mesurée sous un abonnement : on garde la mesure ; période non mesurée sous le même abonnement : rythme quotidien moyen mesuré sous cet abonnement ;
- période sous un autre abonnement : raisonne en **valeur API par jour** (les quotas suivent à peu près le coût) : valeur mesurée par jour × rapport des limites (Pro = 1/5 de Max 5x), **seulement si la personne confirme qu'elle touchait la limite**. Sinon, demande-lui comment elle l'utilisait ;
- convertis ensuite cette valeur en tokens **au tarif effectif des modèles disponibles à cette période** (vérifie leurs dates de sortie, et calcule le coût par million de tokens observé dans ses propres données pour chaque modèle). Un modèle plus récent et moins cher donne plus de tokens pour le même quota. Demande quels modèles la personne utilisait, si elle lançait des sous-agents, et si elle a reçu des crédits offerts ;
- donne aussi une fourchette haute (avec le mois le plus chargé comme référence) et précise que le chat n'est pas compté.

Écris `estimate.json` et passe-le avec `--estimate`. La story affiche alors un seul total de tokens (celui de l'estimation), sans distinguer mesuré et estimé, ainsi que la valeur API. Le prix payé pour l'abonnement ne s'affiche nulle part. Garde le détail (`parts`, `note`) pour l'expliquer dans ta réponse :
```json
{"label": "4 déc. 2025 → 3 déc. 2026", "total_tokens": 8480000000,
 "parts": [{"label": "Abonnement A, à la limite (est.)", "period": "4 déc. → 19 août", "tokens": 3360000000, "measured": false},
           {"label": "Abonnement B, mesuré", "period": "20 août → 3 déc.", "tokens": 5120000000, "measured": true}],
 "value_usd": 4800, "paid_eur": 400, "ratio": 11, "note": "Méthode en une phrase."}
```

### 3. Première conversation de l'année (facultatif, claude.ai seulement)

Si tu as les outils d'historique des conversations, retrouve la plus ancienne de l'année (`recent_chats` avec `before` fin janvier, en remontant). Montre son titre à la personne et demande-lui si elle veut l'afficher. Passe-le avec `--first-chat "AAAA-MM-JJ|titre court"`.

**Ne déduis jamais la part de Claude des commits.** La mention `Co-authored-by: Claude` dépend des projets, des réglages et des règles de chaque employeur, et elle a changé en cours d'année. L'implication de Claude se mesure avec l'usage (tokens, sessions, journaux), jamais avec ces mentions.

### 4. Journaux Claude Code (facultatif)

`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/claude_logs_stats.py --out logs-NOM_MACHINE.json` sur chaque machine (sous Windows : `--dir "%USERPROFILE%\.claude\projects"`). Il ne sort que des compteurs (sessions, prompts, appels d'outils, fichiers modifiés, plus longue session). Ils alimentent les cartes prompts, actions par prompt, fichiers et plus longue session quand il n'y a pas de données T3.

## Calcul et génération

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/compute_stats.py --name "Prénom" --year 2026 \
  --git git.json --usage usage-pc.json --usage usage-devbox.json --usage-manual usage-manual.json \
  --group "Orbit=orbit-app,orbit-infra" --desc "Orbit=Planificateur de trajets" \
  --exclude depot-client-confidentiel --out stats.json
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/build_wrapped.py stats.json wrapped.html
```

- `--group` fusionne plusieurs dépôts sous un nom de projet, `--desc` ajoute une ligne de description, `--exclude` retire un dépôt.
- **Confidentialité** : les noms de dépôts apparaissent sur la page. Avant de générer, montre la liste à la personne et propose d'exclure ou de renommer les dépôts clients ou internes (un `--group` à un seul membre renomme).
- Relis le résumé que `compute_stats.py` affiche. Signale tout chiffre bizarre (zéro commit, dates hors de l'année, auteur mal filtré) avant de construire la page.

## Livraison

- Si l'outil Artifact est disponible, publie `wrapped.html` comme artifact (titre « Claude Wrapped 2026 »). Sinon, envoie le fichier HTML.
- Ne retouche pas le modèle à la main pour une personne : tout passe par `stats.json`. Pour changer le design, modifie `${CLAUDE_PLUGIN_ROOT}/assets/template.html` (le marqueur `window.WRAPPED=null;` doit rester).
- Dans ta réponse, dis en une ligne quelles sources ont été prises en compte et sur quelle période.

## Images à partager en story

`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/render_share.py wrapped.html images/` exporte jusqu'à 15 posters PNG en 1080×1920, sur le modèle des images que les Wrapped de fin d'année génèrent quand on appuie sur « Partager » (et non des captures de la story) : une seule couleur de texte par image, titre qui tutoie la personne, comme le reste du Wrapped, et une petite phrase complice quand elle a du sens (selon le palier de tokens, l'heure préférée, l'outil n° 1…) (« Tes tokens de l'année », « Ton heure préférée », « Tes outils préférés »), fond granuleux avec une tache thermique organique, gros chiffre avec halo, pastille ronde à l'initiale de la personne et « CLAUDE WRAPPED 2026 » en pied de page. Images : `recap` (objets chromés, top projets et top modèles, tokens, statut), `favoris` (projet, modèle, agent et outil préférés), `tokens`, quatre équivalents rigolos (`anneaux` : séance record en « fois le Seigneur des anneaux en version longue », trilogie comptée 12 h 06 ; `livres` : tokens écrits en « fois Les Misérables » à 750 000 tokens l'exemplaire ; `semaines` : heures de runs des agents en semaines de 40 h ; `papier` : lignes ajoutées imprimées à 50 par feuille de 0,1 mm), `debut`, `outils`, `minuit`, `seance`, `statut`, `espace`, `modele`, `top-modeles`. Il faut Playwright (`pip install playwright && playwright install chromium`). Envoie les images à la personne avec la page. Dans la story, « Partager la story » ouvre le poster correspondant.

La page affiche un poster seul si on ajoute `#share-<id>` à son adresse (par exemple `#share-recap`).

`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/render_reel.py wrapped.html wrapped-story.mp4` filme une vidéo verticale 1080×1920 à 30 images/s d'environ 55 s (une story Instagram dure 60 s au plus), avec les cartes les plus parlantes, dans un ordre qui raconte l'année (combien, comment, quand, qui) : intro, première conversation ; « riche en tokens », compteur, plus gros jour, « fois Les Misérables » ; sessions, prompts, actions par prompt, heures de travail des agents, séance record ; question puis heure préférée, commits et pile de papier, série ; statut, espace de dev ; « 2026 ». Pas de récap ni de cartes sur les modèles. Les cartes durent 3 s (2 s pour les accroches d'une ligne, plus pour la date qui défile et le compteur). Elle est filmée d'une traite, avec une barre segmentée en haut (un segment par carte, tous de même largeur, chacun se remplit à la vitesse de sa carte), et deux sortes de transitions : entre deux chapitres, toute la carte glisse par-dessus la précédente comme quand on passe à la story suivante ; dans une même séquence (annonce puis chiffre, question puis réponse, sessions puis prompts puis actions…), le fond reste en place et seul le texte change, en zoom, vers le haut, en flou ou en glissement latéral. La page fait les mêmes transitions quand on avance d'une carte. La page tourne sur une horloge virtuelle et chaque image n'est capturée qu'une fois dessinée, donc l'animation est fluide même sur une machine lente (compte quelques minutes). Pas de son : la personne ajoute une musique dans Instagram. Pour changer les cartes ou leur durée, passe `id:secondes,id:secondes` en troisième argument.

La vidéo garde le contenu dans la zone qu'Instagram ne recouvre pas (ni l'en-tête du haut, ni la barre de réponse du bas).

La page elle-même affiche une carte seule, sans interface, si on ajoute `#share-<id>` à son adresse (par exemple `#share-recap`).

Les gros chiffres et les titres se réduisent tout seuls s'ils débordent, et une carte trop chargée se resserre. Vérifie quand même le rendu au format téléphone si tu ajoutes des cartes.

## Les cartes

Dans l'ordre, chacune seulement si ses données existent :
Chaque carte porte une seule idée : un chiffre, son libellé, au plus une phrase courte.

intro · « Reprenons du début » (la date défile jusqu'à la première conversation) · « L'année a été riche en tokens » puis compteur sur une échelle absolue à 9 paliers aux noms geek (Hello, world < 10 M, Prompt kiddie, Vibe coder 100 M, Contexte saturé 500 M, 10x engineer 1 Md, It's over 9000 3 Md, 429 Too Many Requests 10 Md, Pénurie de GPU 20 Md, Singularité 50 Md, chacun avec sa petite phrase qui s'affiche une fois le compteur arrêté, par exemple « La pénurie de GPU, c'est un peu ta faute. » ; total de l'estimation s'il y en a une) · tokens écrits en « fois Les Misérables » · part du cache · plus gros jour (avec les barres des 90 derniers jours) · question puis heure préférée (« Oiseau de nuit ? », avec les barres des 24 heures) · sessions puis agents préférés · prompts · actions par prompt et outils · heures de travail des agents · plus longue séance · « ça faisait des étincelles » puis statut de dev (préfixes conventional commits) · commits · heure de pointe · série · compte à rebours des projets (N° 3, N° 2, N° 1, top 5, pochettes thermiques générées) · portail puis espace de dev (illustration floue et lumineuse, ciel et texte selon l'heure préférée) · paquet, cartes holo N° 3, N° 2, N° 1 et top modèles (en part des tokens) · « Oh, et encore une chose ! » puis premier commit · « 2026 » · « Wow, quelle année ! » · récap.

La lecture est automatique (3 à 9 s par carte). Toucher à droite pour avancer, à gauche ou la flèche en haut pour revenir, appui long pour mettre en pause. « Partager la story » affiche la carte seule pour une capture d'écran (et copie le texte du récap sur la dernière). Sur ordinateur, les flèches du clavier et la barre d'espace marchent aussi.
