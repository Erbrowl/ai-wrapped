# AI Wrapped

Ton année avec Claude et tes agents IA, façon Wrapped de fin d'année : tokens, prompts, séances de nuit, projets préférés… en story animée, en posters à partager et en vidéo prête pour Instagram.

<p align="center"><img src="docs/demo.gif" width="300" alt="Le compteur de tokens qui s'emballe, puis l'heure préférée"></p>

<p align="center">
<img src="docs/tokens.jpg" width="180" alt="Poster des tokens de l'année">
<img src="docs/anneaux.jpg" width="180" alt="Poster de la séance record">
<img src="docs/minuit.jpg" width="180" alt="Poster de l'heure préférée">
<img src="docs/recap.jpg" width="180" alt="Poster du récap">
</p>

<sub>Démo générée avec un profil fictif.</sub>

## Ce que tu obtiens

- **Une story animée** (une page HTML) : une quarantaine de cartes qui défilent toutes seules, avec un compteur de tokens à 9 paliers (de « Hello, world » à « Singularité »), un compte à rebours de tes projets, un booster de cartes à collectionner pour tes modèles et ton « statut de dev ».
- **Des posters à partager** en 1080×1920 : tokens, séance record, heure préférée, statut, espace de dev, et des équivalents absurdes (tes tokens en « fois Les Misérables », ton code imprimé en centimètres de papier…).
- **Une vidéo d'environ 55 s** en 1080×1920, sous la limite d'une story Instagram, avec une barre de progression façon stories et des transitions de swipe. Ajoute la musique dans Instagram.

## Installation

Dans Claude Code :

```
/plugin marketplace add Erbrowl/ai-wrapped
/plugin install ai-wrapped@ai-wrapped
```

Puis demande simplement : « Fais-moi mon AI Wrapped ».

Le skill est aussi utilisable seul : copie `plugins/ai-wrapped/skills/ai-wrapped` dans ton dossier de skills.

## D'où viennent les chiffres

Claude collecte tout en local :

| Source | Ce qui en sort |
|---|---|
| Tes dépôts git | commits, lignes, heures, séries, projets préférés |
| [ccusage](https://github.com/ryoppippi/ccusage) | tokens, modèles, coût au prix de l'API |
| T3 Code (si tu l'utilises) | sessions, prompts, actions des agents, séances |
| Les journaux de Claude Code (`~/.claude/projects`) | sessions, prompts, outils |

Pour les mois sans journaux, le skill peut estimer ton usage à partir de ton abonnement de l'époque. L'estimation est présentée comme telle pendant la collecte.

Astuce : Claude Code efface ses journaux après 30 jours par défaut. Pour garder ton historique jusqu'au prochain Wrapped, ajoute `"cleanupPeriodDays": 3650` à ton `~/.claude/settings.json`.

## Confidentialité

Rien ne quitte ta machine : les scripts lisent tes fichiers en local et la page générée est un fichier HTML autonome. Tu choisis les dépôts à inclure, à exclure ou à renommer avant de partager quoi que ce soit. Le contenu de tes conversations n'est pas analysé : les scripts comptent des messages, des outils et des horaires.

## Prérequis

- Python 3.10 ou plus
- Pour les posters et la vidéo : [Playwright](https://playwright.dev/python/) (`pip install playwright && playwright install chromium`) et [ffmpeg](https://ffmpeg.org/)

## Scripts

Tout est dans `plugins/ai-wrapped/skills/ai-wrapped/scripts`. Claude les enchaîne pour toi, mais tu peux aussi les lancer à la main :

```
python3 collect_git.py --root ~/code --author "ton@email" --year 2026 > git.json
python3 compute_stats.py --name "Alex" --year 2026 --git git.json --out stats.json
python3 build_wrapped.py stats.json wrapped.html
python3 render_share.py wrapped.html images/
python3 render_reel.py wrapped.html wrapped-story.mp4
```

Pour essayer sans tes données, depuis la racine du dépôt :

```
python3 plugins/ai-wrapped/skills/ai-wrapped/scripts/build_wrapped.py examples/demo-stats.json demo.html
```

## Avertissement

Projet perso et non officiel, sans lien avec Anthropic ni avec Spotify. « Claude » est une marque d'Anthropic. Les estimations de tokens et de coût sont des ordres de grandeur.

## Licence

MIT
