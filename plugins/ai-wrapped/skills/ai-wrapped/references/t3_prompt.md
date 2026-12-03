# Prompt à donner à un agent sur une machine qui fait tourner T3 Code

Copie ce prompt tel quel dans une session Claude (Claude Code ou T3) sur la machine concernée. Il produit `~/t3-stats.json`, à passer ensuite à `compute_stats.py --t3`.

```
Je prépare un « Wrapped » de mon année avec mes agents IA. J'ai besoin de statistiques agrégées tirées de T3 Code sur cette machine. Uniquement des compteurs : aucun texte de message, titre de fil, prompt, chemin de fichier ni nom de projet ne doit apparaître dans le résultat.

Contraintes :
- Ouvre ~/.t3/userdata/statev2.sqlite en lecture seule (sqlite3 en Python, URI "file:...?mode=ro"), sans le copier. Ne modifie rien dans ~/.t3.
- Fuseau horaire local de la machine pour les heures, jours et jours de semaine.
- Si des fils anciens ont été importés dans les tables orchestration_v2_* (voir orchestration_v2_legacy_imports), base-toi sur les tables v2 et ne compte rien deux fois. Indique dans activity_since la date à partir de laquelle runs et appels d'outils sont complets.
- Exclus des prompts tout ce qui est écrit par des agents (sous-agents, notifications, envois entre fils) : seuls les messages que j'ai tapés comptent. Les fils enfants (orchestration_v2_projection_subagents.child_thread_id) ne sont pas des fils lancés par moi.

Sources :
1. statev2.sqlite : orchestration_v2_projection_threads, _messages, _turn_items, _runs, _subagents, _thread_item_counts, projection_projects, projection_thread_pull_requests. Regarde payload_json si nécessaire, sans jamais en recopier le contenu.
2. ~/.t3/userdata/usage-scan-cache-v*.json : le cache du panneau Usage. Décode les tableaux "r" (vérifie leur format dans le code de T3 si besoin), reconstitue les tokens par jour et par modèle, et compare avec ce qu'affiche le panneau Usage. Note les sources qu'il couvre (clé "sources") : ce sont les dossiers de journaux déjà comptés.

Écris ~/t3-stats.json avec exactement cette forme (null quand une valeur n'est pas fiable), puis affiche-le :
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

Ensuite, en quelques lignes : la table ou le fichier et le filtre de chaque chiffre, les dossiers de journaux couverts par le cache d'usage, et ce dont tu n'es pas sûr.
```
