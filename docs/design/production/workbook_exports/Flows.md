# Sheet: Flows

| Flows |  |  |  |  |
| --- | --- | --- | --- | --- |
| Spécification exploitable pour production UI/UX, game design et implémentation. |  |  |  |  |
|  |  |  |  |  |
| Parcours | Enchaînement écran | Résultat attendu | API | Priorité |
| Premier lancement | Splash -> mode -> consentement -> onboarding -> hall | Le joueur teste en démo ou passe au réel. | GET /health, GET/PUT /game/session, GET/PUT /game/consent | P0 |
| Scan marché | Hub -> Radar -> Scanner -> résultat -> Salle de tri | Le joueur transforme sources en offres découvertes. | POST /game/commands/scan | P0 |
| Qualification | Salle de tri -> qualification -> Quest Board | Les offres deviennent quêtes pertinentes ou rejetées. | POST /game/commands/qualify | P0 |
| Candidature ciblée | Quest Board -> détail offre -> Forge -> Campagnes | Offre qualifiée devient dossier prêt. | /openings/{id}, /cv/generate, /applications | P1 |
| Envoi prudent | Campagnes -> dry run -> confirmation -> envoi | Action réelle seulement après préflight et consentement. | /applications/{id}/send | P1 |
| Relance | Journal -> candidature sent -> followup -> notification | Maintenir pression douce sans spam. | /applications/{id}/followup | P1 |
| Entretien | Réponse positive -> Salle entretien -> simulation -> feedback | Transformer opportunité en préparation concrète. | /interview/* | P2 |
| Preuve administrative | Archives -> preview -> consentement -> proof pack | Produire preuve exploitable hors jeu. | /admin/reporting/proof-pack | P2 |
