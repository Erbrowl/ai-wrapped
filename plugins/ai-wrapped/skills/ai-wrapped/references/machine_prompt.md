# Prompt à donner à un agent sur un autre poste (PC, poste pro, WSL, devcontainers)

Copie ce prompt dans une session Claude sur le poste concerné. Il cherche toutes les traces locales d'agents (T3, Claude Code en terminal ou dans VS Code, sous Windows, WSL ou devcontainers) et produit des fichiers à passer à `compute_stats.py`.

```
Je prépare un « Wrapped » de mon année avec mes agents IA. Fais l'inventaire de toutes les traces d'agents sur ce poste et sors des statistiques agrégées. Uniquement des compteurs et des dates : aucun prompt, message, titre, chemin de fichier, nom de projet ou nom de client dans les résultats. Lecture seule partout, aucune modification.

1. Inventaire (montre-le-moi avant de calculer) :
   - Côté Windows et dans chaque distribution WSL (wsl -l -v ; dans WSL, le home Windows est sous /mnt/c/Users/...) : dossiers .claude (projects/*.jsonl = sessions Claude Code, y compris celles de l'extension VS Code), dossiers .t3 (base userdata/statev2.sqlite et usage-scan-cache-v*.json), variable CLAUDE_CONFIG_DIR.
   - Volumes Docker et dossiers persistants de devcontainers qui contiennent un .claude (docker volume ls, docker volume inspect ; dossiers montés sur /root/.claude ou /home/*/.claude).
   - Pour chaque emplacement : nombre de fichiers, plage de dates, et s'il est déjà couvert par le cache d'usage de T3 (clé "sources" du cache). Un même journal ne doit jamais être compté deux fois.
   - Par quel compte passe chaque emplacement : abonnement Claude personnel, ou passerelle ou clé API d'entreprise (ANTHROPIC_BASE_URL, ANTHROPIC_API_KEY, réglages "env" de settings.json, apiKeyHelper). Donne seulement la catégorie, jamais la clé ni l'URL.

2. Pour T3 (s'il est présent) : ~/t3-stats-<poste>.json, en suivant exactement les règles et la forme de ce schéma :
{
    "period": {"start": "AAAA-MM-JJ", "end": "AAAA-MM-JJ"},
    "activity_since": "AAAA-MM-JJ ou null (date à partir de laquelle runs et appels d'outils sont complets)",
    "threads_user": 0, "threads_subagent": 0, "projects": 0,
    "prompts": 0, "assistant_messages": 0,
    "runs": 0, "run_hours_total": 0.0, "longest_run": {"minutes": 0.0, "date": "AAAA-MM-JJ"},
    "tool_calls": {"command_execution": 0, "file_change": 0, "web_search": 0, "dynamic_tool": 0, "subagent": 0},
    "tool_failures": 0, "files_changed_distinct": 0, "pull_requests": 0,
    "longest_thread": {"items": 0, "date": "AAAA-MM-JJ"},
    "longest_work_streak_hours": {"hours": 0.0, "date": "AAAA-MM-JJ", "rule": "activité continue avec des pauses de moins de 30 min"},
    "prompts_by_day": {"AAAA-MM-JJ": 0},
    "prompts_by_hour": [24 entiers, de 0 h à 23 h],
    "prompts_by_weekday": [7 entiers, du lundi au dimanche],
    "usage": {"start": "AAAA-MM-JJ", "end": "AAAA-MM-JJ", "sessions": 0, "total_tokens": 0, "output_tokens": 0, "cache_read_tokens": 0,
              "by_model": {"nom-du-modèle": 0}, "by_day": {"AAAA-MM-JJ": 0}}
   }
   Règles : base ouverte en lecture seule sans copie ; heure locale ; seuls les prompts que j'ai tapés comptent (pas les sous-agents ni les notifications) ; tables v2 seulement si des fils anciens y ont été importés ; activity_since = date à partir de laquelle runs et appels d'outils sont complets.

3. Pour chaque emplacement de journaux Claude Code NON couvert par T3 :
   - logs-<poste>-<lieu>.json avec : sessions, prompts (messages que j'ai tapés, hors tool_result, isMeta et isSidechain), replies, start, end, active_days, tools (nombre d'appels par nom d'outil), tool_calls, files_edited (fichiers distincts touchés par Edit, Write, MultiEdit et NotebookEdit), models (messages par modèle), longest_session_h, longest_session_date, prompt_hours (24 entiers), busiest_prompt_day [date, nombre].
   - usage-<poste>-<lieu>.json : la sortie de `npx -y ccusage@latest daily --json` avec CLAUDE_CONFIG_DIR pointé sur ce dossier. Si npx n'est pas disponible, ou si une politique du poste l'interdit, dis-le et passe.
   - <lieu> est une étiquette générique (windows, wsl, devcontainer-1…), pas un nom de projet.

4. Pour finir, un résumé de quelques lignes : les fichiers produits, ce que couvre chacun (dates, compte personnel ou d'entreprise), les doublons écartés, et ce dont tu n'es pas sûr. Rappelle que Claude Code efface par défaut ses journaux après 30 jours.
```
