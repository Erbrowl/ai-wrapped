# AI Wrapped

[English](README.md) | Français

Ton année avec Claude et tes agents IA, façon Wrapped de fin d'année : tokens, prompts, séances de nuit, projets préférés… en story animée, en posters à partager et en vidéo prête pour Instagram.

<p align="center"><img src="docs/demo.gif" width="300" alt="Le compteur de tokens qui s'emballe, puis l'heure préférée"></p>

<p align="center">
<img src="docs/tokens.jpg" width="180" alt="Poster des tokens de l'année">
<img src="docs/anneaux.jpg" width="180" alt="Poster de la séance record">
<img src="docs/minuit.jpg" width="180" alt="Poster de l'heure préférée">
<img src="docs/recap.jpg" width="180" alt="Poster du récap">
</p>

<sub>Démo générée avec un profil fictif, ici en anglais ; la story existe aussi en français.</sub>

## Ce que tu obtiens

- **Une story animée** (une page HTML) : une quarantaine de cartes qui défilent toutes seules, avec un compteur de tokens à 9 paliers (de « Hello, world » à « Singularité »), un compte à rebours de tes projets, un booster de cartes à collectionner pour tes modèles et ton « statut de dev ».
- **Des posters à partager** en 1080×1920 : tokens, séance record, heure préférée, statut, espace de dev, et des équivalents absurdes (tes tokens en « fois Les Misérables », ton code imprimé en centimètres de papier…).
- **Une vidéo d'environ 55 s** en 1080×1920, sous la limite d'une story Instagram, avec une barre de progression façon stories et des transitions de swipe. Ajoute la musique dans Instagram.

La page, les posters et la vidéo existent en anglais et en français : écris en français à Claude et il génère la version française.

## Ce qui le rend unique

Deux Wrapped ne se ressemblent pas : chaque carte est calculée à partir de tes propres chiffres, et une carte sans données ne s'affiche tout simplement pas.

| Quoi | D'où ça vient | Résultats possibles |
|---|---|---|
| Palier de tokens | ton total de l'année | Hello, world · Prompt kiddie · Vibe coder · Contexte saturé · 10x engineer · It's over 9000 · 429 Too Many Requests · Pénurie de GPU · Singularité |
| Statut de dev | la façon dont tes agents travaillent : sous-agents, outils MCP, web, actions par prompt, commandes, modifications, modèles | Le chef d'orchestre · Le branché · Le chercheur · Le pilote automatique · L'enfant du terminal · La plume · Le causeur · Le fidèle · Le dégustateur · Le couteau suisse |
| Côté git du statut | les préfixes de tes commits conventionnels | L'architecte qui documente · Le gardien des tests · Le pompier de service · Le jardinier du code · Le noctambule · Le bâtisseur |
| Chronotype | l'heure où tu écris (ou commites) le plus | Oiseau de nuit (avant 5 h) · Lève-tôt (5 h à 8 h) · Plutôt matin (8 h à midi) · Plutôt après-midi (midi à 17 h) · Plutôt soirée (17 h à 21 h) · Couche-tard (après 21 h), chacun avec son espace de dev et sa phrase |
| Ta semaine | l'activité par jour de la semaine | ton jour préféré, et guerrier du week-end (40 % ou plus le week-end), week-end sacré (10 % ou moins) ou entre les deux |
| Ton année | l'activité mois par mois, dès 4 mois de données | N fois plus fort en fin d'année · départ canon · un mois record · un pic en plein été · un rythme régulier |

Le statut vient de ton usage des agents et de Claude dès qu'il y en a ; avec git seul, le persona git prend le relais, et avec les deux, il suit en seconde ligne.

Le titre et l'assistant cité dans les phrases viennent aussi de tes données : « Claude Wrapped » quand Claude fait 80 % ou plus de ton usage, « GPT Wrapped » (avec Codex dans les phrases) ou « Gemini Wrapped » de la même façon, et « AI Wrapped » avec des phrases sur « tes agents » pour un mélange. Claude te les propose avant de construire la page, et tu peux en choisir d'autres ou écrire les tiens (`--title` et `--ai` de `compute_stats.py`).

| Source | Cartes qu'elle ajoute |
|---|---|
| Logs Claude Code | tokens, modèles, prompts, actions par prompt et outils préférés, fichiers touchés, plus longue session, heure, jour et année |
| Logs Codex | tokens, modèles, prompts, heure, jour et année |
| T3 Code | sessions, heures de travail des agents, plus longue séance non-stop, outils préférés, heure, jour et année |
| git | commits, heure de pointe, série, compte à rebours des projets, premier commit, persona git |
| Export claude.ai | conversations et mois le plus actif, première conversation (avec un titre que tu valides), ton année sans logs d'agents |

## Installation

Dans Claude Code :

```
/plugin marketplace add Erbrowl/ai-wrapped
/plugin install ai-wrapped@ai-wrapped
```

Puis demande simplement : « Fais-moi mon AI Wrapped », ou lance `/ai-wrapped`.

## Les skills

| Skill | Rôle |
|---|---|
| `/ai-wrapped` | Point d'entrée : demande ce qui manque, crée un dossier de travail, puis enchaîne les autres |
| `/ai-wrapped:collect` | Réunit toutes les sources ci-dessous dans le dossier de travail, sans double comptage |
| `/ai-wrapped:estimate` | Total mesuré ou extrapolé ; demande tes abonnements passés si les journaux ne couvrent pas l'année |
| `/ai-wrapped:html` | Calcule les stats et construit la page de la story |
| `/ai-wrapped:stories` | Exporte les posters |
| `/ai-wrapped:video` | Filme la vidéo |

## D'où viennent les chiffres

Claude collecte tout en local :

| Source | Ce qui en sort |
|---|---|
| Tes dépôts git | commits, lignes, heures, séries, projets préférés |
| Les journaux de Claude Code (`~/.claude/projects`) | tokens, modèles, sessions, prompts, outils |
| Les journaux de Codex (`~/.codex/sessions`) | tokens, sessions, prompts |
| T3 Code (**bêta** : lit le schéma interne de T3, peut casser à une mise à jour) | fils, prompts, actions des agents, heures de runs, tokens |
| claude.ai / l'app Claude, par un export de données | conversations et messages (pas de tokens) |
| [ccusage](https://github.com/ryoppippi/ccusage) (facultatif) | tokens, modèles, coût au prix de l'API |
| Des tableaux de bord recopiés à la main | totaux sur une période plus longue |

Le skill `collect` commence par chercher jusqu'où remonte ton historique : `retention_scan.py` liste, par machine, les mois avec des données de tokens, avec de l'activité seulement, ou sans rien, ainsi que des indices du compte comme la date de ton premier token Claude Code et ton abonnement actuel. Pour les mois plus anciens, il t'oriente vers les sources côté compte : l'export de données de claude.ai, ton historique de facturation (l'abonnement mois par mois), l'export d'usage de la Console pour les clés d'API.

Pour les mois sans journaux, le skill `estimate` peut extrapoler à partir de l'abonnement que tu avais alors, prérempli à partir de ces indices et confirmé par toi mois par mois. La méthode, la fourchette et un indice de confiance te sont expliqués dans la conversation ; la story n'affiche qu'un total.

## Plusieurs machines

Dis à Claude quelles autres machines tu utilises (PC Windows, Mac, portable du travail, WSL, serveur) et quel agent y tourne. Pour chacune, il te donne un prompt à coller dans Claude Code ou Codex sur cette machine : l'agent de là-bas écrit et lance l'extraction avec ce que la machine a déjà (Python, PowerShell, Node, un shell), sans rien installer ni passer par le réseau, et lit Claude Code, Codex, T3 Code (facultatif, s'il est là) et, si tu le demandes, git. Il écrit `ai-wrapped-<machine>.zip` (des comptes et des dates) dans son dossier courant et t'affiche les chiffres. Ramène ce fichier sur ta machine principale (copie, dossier partagé, clé USB, ou pièce jointe dans la conversation) : Claude vérifie chaque fichier contre son schéma, le décompresse et l'ajoute aux totaux, en te prévenant si un dossier a été lu deux fois. Une machine qui a Python peut lancer une commande d'une ligne à la place (`machine_kit.py --command`).

**Attention à Claude Code sur une machine où il n'a pas tourné depuis longtemps** : il efface les transcriptions plus anciennes que `cleanupPeriodDays` (30 jours par défaut), et ce nettoyage peut se faire à son démarrage. Colle le prompt dans Codex là-bas, ou règle d'abord à la main `"cleanupPeriodDays": 3650` dans le `~/.claude/settings.json` de cette machine, ce qui garde aussi ton historique jusqu'au prochain Wrapped.

## Où arrivent les résultats

Tout va dans ton dossier de travail (`~/ai-wrapped-<année>/` par défaut), les livrables dans `out/` : `wrapped.html`, `posters/` et `wrapped-story.mp4`. Claude te donne leurs chemins et propose de les ouvrir ; s'il tourne sur une machine distante, il te donne la commande `scp` pour les récupérer, et là où les artefacts existent il peut publier la page avec les posters et la vidéo, après te l'avoir demandé. Pour les poster, passe-les sur ton téléphone avec ce que tu utilises déjà (drive, AirDrop, un message à toi-même).

## Confidentialité

Rien ne quitte ta machine : les scripts lisent tes fichiers en local et la page générée est un fichier HTML autonome. Ils comptent des messages, des outils et des horaires ; le contenu de tes conversations, prompts et commits n'est pas analysé. Tu choisis les dépôts à inclure, à exclure ou à renommer avant de partager quoi que ce soit.

## Prérequis

- Python 3.10 ou plus (bibliothèque standard seulement)
- Pour les posters et la vidéo : [Playwright](https://playwright.dev/python/) (`pip install playwright && playwright install chromium`) et, pour la vidéo, [ffmpeg](https://ffmpeg.org/)

## Lancer les scripts à la main

Tout est dans `plugins/ai-wrapped/scripts`. Claude les enchaîne pour toi, mais tu peux aussi les lancer toi-même :

```
S=plugins/ai-wrapped/scripts
python3 $S/retention_scan.py --machine portable --git-root ~/code
python3 $S/collect_git.py --root ~/code --author "ton@email" --year 2026 --out git.json
python3 $S/claude_logs_stats.py --out logs.json --usage-out usage-claude.json
python3 $S/compute_stats.py --name "Alex" --year 2026 --lang fr --git git.json --usage usage-claude.json --logs logs.json --out stats.json
python3 $S/estimate.py stats.json --retention retention-portable.json --suggest-plans plans-suggested.json
python3 $S/estimate.py stats.json --plans plans.json --lang fr --out estimate.json
python3 $S/compute_stats.py --name "Alex" --year 2026 --lang fr --git git.json --usage usage-claude.json --logs logs.json --estimate estimate.json --out stats.json
python3 $S/build_wrapped.py stats.json out/wrapped.html
python3 $S/render_share.py out/wrapped.html out/posters/
python3 $S/render_reel.py out/wrapped.html out/wrapped-story.mp4 --max-mb 15
python3 $S/machine_kit.py --machine pc --year 2026 --lang fr       # un prompt pour l'agent d'une autre machine
python3 $S/import_machine.py ai-wrapped-pc.zip --work .            # puis ajouter ses fichiers à compute_stats
```

Pour essayer sans tes données, depuis la racine du dépôt :

```
python3 plugins/ai-wrapped/scripts/build_wrapped.py examples/demo-stats.fr.json demo-fr.html
```

## Avertissement

Projet perso et non officiel, sans lien avec Anthropic ni avec Spotify. « Claude » est une marque d'Anthropic. Les estimations de tokens et de coût sont des ordres de grandeur.

## Licence

MIT
