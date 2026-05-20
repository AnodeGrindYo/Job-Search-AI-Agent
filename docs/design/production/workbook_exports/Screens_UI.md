# Sheet: Screens_UI

| Screens_UI |  |  |  |  |  |
| --- | --- | --- | --- | --- | --- |
| Spécification exploitable pour production UI/UX, game design et implémentation. |  |  |  |  |  |
|  |  |  |  |  |  |
| Menu / composant | Moment | Contenu | Comportement UX | Dépendances API | Priorité |
| HUD principal | Permanent | Mode, machine, readiness, alertes, relances dues. | Toujours visible sans masquer la carte. | GET /game/state, GET /dashboard | P0 |
| Inspecteur contextuel | Sélection objet | Détail, statut, score, action principale, actions secondaires. | Panneau droit desktop, bottom sheet mobile. | Tous endpoints détail | P0 |
| Menu pause | Pause jeu | Reprendre, paramètres, consentements, accessibilité, quitter. | Permet aussi de pause le worker. | POST /game/commands/pause | P0 |
| Terminal Radar | Pièce radar | Sources actives, rendement, scan, coverage. | Table lisible + cartes de sources. | GET /sources, POST /game/commands/scan | P0 |
| Quest Board | Offres qualifiées | Cartes d’offres filtrables par score/fraîcheur/remote. | Priorité aux cartes, pas au tableau brut. | GET /openings | P1 |
| Forge Panel | Documents | CV profile, génération, lettres, PDF, brouillons. | Afficher les manques avant action. | GET/POST /cv/* | P1 |
| Préflight envoi | Avant email réel | Destinataire, sujet, documents, issues, dry run, consentement. | Dernière barrière avant effet externe. | POST /applications/{id}/send | P1 |
| Journal notifications | Global | Historique filtrable : succès, erreur, action requise, réponse. | Accessible depuis HUD et boîte aux lettres. | WebSocket + /game/state | P1 |
| Consentement modal | Action sensible | Conséquence, données utilisées, permissions requises. | Bloquant, clair, sans esthétique anxiogène. | GET/PUT /game/consent | P0 |
| Archive/export panel | Preuve | Filtres, aperçu lignes, consentement data export, résultat. | Pas d’export opaque. | /admin/reporting/* | P2 |
