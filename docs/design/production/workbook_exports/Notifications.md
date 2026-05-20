# Sheet: Notifications

| Notifications |  |  |  |  |  |
| --- | --- | --- | --- | --- | --- |
| Spécification exploitable pour production UI/UX, game design et implémentation. |  |  |  |  |  |
|  |  |  |  |  |  |
| Type | Exemple | Canal | Durée | Priorité | Déclencheur |
| Info | Scan terminé | Toast + journal | 3s + historique | Bas | GAME_SCAN_COMPLETED |
| Succès | CV généré | Animation forge + badge | 5s + historique | Moyen | CV generated |
| Action requise | Profil incomplet | Badge salle + carte tâche | Persistant | Haut | profile completeness < threshold |
| Sensible | Envoi réel demandé | Modale consentement | Bloquant | Critique | send_permission required |
| Erreur | SMTP non configuré | Alerte rouge + action proposée | Persistant | Critique | SMTP_NOT_CONFIGURED |
| Opportunité | Nouvelle offre très pertinente | Carte dorée + son discret | Persistant jusqu’à vue | Haut | relevance_score >= threshold |
| Rappel | Relance due aujourd’hui | Badge journal + toast | Persistant | Haut | next_followup_at <= today |
| Réponse | Réponse détectée | Notification forte + journal ouvert | Persistant | Critique positive | response_detection |
