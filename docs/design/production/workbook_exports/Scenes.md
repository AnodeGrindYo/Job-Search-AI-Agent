# Sheet: Scenes

| Scenes |  |  |  |  |  |  |  |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Spécification exploitable pour production UI/UX, game design et implémentation. |  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |  |
| Scène | Fonction | Décor / disposition | Interactions | API / état | Effet réel | Priorité | Intention UX |
| Ville extérieure | Hub top-down | Rues pixel art, panneaux absurdes, bâtiments évolutifs. | Entrer dans FastJobCrawler, voir bâtiments futurs. | GET /game/session, GET /game/state | Non | P2 | La ville montre que le projet dépasse la recherche d’emploi. |
| Façade FastJobCrawler | Transition bâtiment | Bureau hybride : startup bricolée, centre administratif, usine miniature. | Entrer, voir état machine en façade. | GET /game/state | Non | P2 | La façade affiche idle/running/error. |
| Hall d’entrée | Accueil / onboarding | Comptoir, plan du bâtiment, panneaux profil/mode/permissions. | Commencer onboarding, choisir mode, voir readiness. | GET /onboarding/progress, GET /profile, GET /game/state | Non | P0 | Première salle, rassurante. |
| Salle de contrôle | Machine / worker | Grand tapis roulant central, écrans workflow, boutons pause/reprise. | Voir worker, pause, resume, logs. | GET /workflow/status, POST /game/commands/pause, POST /game/commands/resume | Semi | P0 | Comprendre si la machine travaille. |
| Radar des sources | Découverte marché | Écrans radar, antennes, cartes de domaines, signaux lumineux. | Scanner, inspecter sources, voir couverture. | GET /sources, POST /game/commands/scan | Oui si scan réel | P0 | Balayage radar pendant scan. |
| Scanner des candidates | Validation sources | Table d’analyse avec URLs capturées, jauges confidence/LLM. | Accepter, rejeter, promouvoir candidates. | GET /candidates, POST /candidates/{id}/promote | Semi | P1 | Eviter le côté tableur brut. |
| Salle de tri | Qualification | Convoyeur de cartes vers bacs : match, rejet, à revoir. | Lancer qualification, consulter stats. | GET /qualification/stats, POST /game/commands/qualify | Semi | P0 | Métaphore très lisible. |
| Tableau des quêtes | Opportunités qualifiées | Grand panneau mural avec cartes d’offres et filtres. | Inspecter offre, choisir quête, passer à la forge. | GET /openings, GET /openings/{id}, GET /companies/{id} | Non | P1 | Écran central côté utilisateur. |
| Forge documentaire | CV et lettres | Imprimantes, enclumes bureau, modèles suspendus, documents lumineux. | Générer CV, lettre, brouillon, PDF. | GET /cv/profile, POST /cv/generate, GET /cv/documents | LLM si lettres | P1 | Production d’artefacts concrets. |
| Bureau des campagnes | Envoi et suivi | Bureaux, convoyeur enveloppes, terminal préflight, voyant SMTP. | Dry run, envoyer, bloquer, consulter issues. | GET /applications, POST /applications/{id}/send | Oui | P1 | Zone sensible : UX claire et prudente. |
| Boîte aux lettres / journal | Réponses et relances | Mur d’enveloppes, journal ouvert, horloge de relance. | Voir relances dues, réponses, feedback. | POST /applications/{id}/followup, GET /learning/feedback | Semi | P1 | Notifications persistantes et priorisées. |
| Salle d’entretien | Préparation active | Table, tableau blanc, chrono, miroir de simulation. | Brief, simulation, feedback, salary prep. | GET/POST /interview/* | LLM possible | P2 | Mini-jeu conversationnel sobre. |
| Archives et preuves | Défense administrative | Classeurs, coffre, machine à tampons, terminal Sheets. | Exporter CSV/JSON, proof pack, sync Sheets. | /admin/exports/*, /admin/reporting/*, /admin/sheets/* | Oui | P2 | Preuves, traçabilité, sérénité. |
| Salle paramètres / consentements | Permissions réelles | Salle calme, panneaux juridiques lisibles, interrupteurs physiques. | Activer réel, automation, send, real data. | GET/PUT /game/consent, GET /settings | Oui | P0 | Pas de dark pattern. |
