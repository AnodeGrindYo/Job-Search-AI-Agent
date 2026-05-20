# FastJobCrawler UI/UX production workbook - Markdown export

Generated from `fastjobcrawler_uiux_production_workbook.xlsx` for Codex readability.

# Sheet: Dashboard

| FastJobCrawler — Workbook UI/UX production |  |  |  |  |  |  |  |
| --- | --- | --- | --- | --- | --- | --- | --- |
|  |  |  |  |  |  |  |  |
| Indicateur | Valeur |  | Priorité | Backlog | Personnages | Scènes | Menus |
| Personnages définis | 12 |  | P0 | 5 | 5 | 5 | 5 |
| Scènes définies | 14 |  | P1 | 4 | 4 | 5 | 4 |
| Écrans / menus | 10 |  | P2 | 3 | 3 | 4 | 1 |
| Parcours | 8 |  |  |  |  |  |  |
| Notifications | 8 |  |  |  |  |  |  |
| Items backlog | 12 |  |  |  |  |  |  |
|  |  |  |  |  |  |  |  |
| Vision | Bâtiment-machine jouable où chaque salle correspond à une fonction API réelle. |  |  |  |  |  |  |
| Règle UX | Jamais d’action réelle sans prévisualisation, consentement et feedback clair. |  |  |  |  |  |  |
| MVP | Hall + HUD + Contrôle + Radar + Qualification + Quest Board + Forge + Campagnes + Journal. |  |  |  |  |  |  |
| Style | Top-down pixel art, bureau administratif, atelier d’automatisation, satire corporate maîtrisée. |  |  |  |  |  |  |


---

# Sheet: Characters

| Characters |  |  |  |  |  |  |  |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Spécification exploitable pour production UI/UX, game design et implémentation. |  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |  |
| Personnage | Catégorie | Rôle | Direction visuelle | Fonction UX | Lieu | Priorité | Assets requis |
| Avatar joueur / joueuse | Principal | Personnage principal customisable | Silhouette pixel art lisible, habits sobres de bureau hackés par des détails personnels. | Point d’ancrage émotionnel. Le joueur pilote sa reconquête d’autonomie. | Toutes les salles | P0 | sprite_idle, walk_4dir, portrait |
| Bud, CEO mascotte | Mascotte | Poulpe orange absurdiste | Petit poulpe orange dans un bocal, badge CEO, posé sur un clavier. | Humanise l’interface sans infantiliser. | Hall, salle de contrôle, succès | P1 | sprite_idle, blink, portrait |
| Le Concierge Système | Guide | Guide du bâtiment | Employé d’accueil bienveillant avec tablette rétro. | Tutoriel, onboarding, permissions. | Hall d’entrée | P0 | portrait, talk, point |
| L’Analyste Radar | PNJ module | Responsable des sources | Casque, écrans verts/bleus, café froid, câbles partout. | Explique sources, candidates, scans et rendement. | Radar / Scanner | P0 | portrait, terminal_loop |
| La Forgeronne CV | PNJ module | Spécialiste documents | Tenue bureau + tablier de forge, imprimante qui crache des CV lumineux. | Transforme offres en CV, lettres et brouillons. | Forge documentaire | P1 | portrait, forge_loop |
| Le Messager SMTP | PNJ module | Agent d’envoi | Employé nerveux près d’un convoyeur d’enveloppes, voyant SMTP. | Dry run, préflight, envoi réel, erreurs SMTP. | Bureau campagnes | P1 | portrait, send_loop, error |
| L’Archiviste des preuves | PNJ module | Gardien des exports | Classeurs, tampons, coffre-fort, terminal Sheets. | Exports, proof pack, master tracker, preuves administratives. | Archives | P2 | portrait, stamp_loop |
| La Coach Entretien | PNJ module | Préparation orale | Coach sobre, tableau blanc, chaises face à face, chronomètre. | Brief entreprise, simulation, feedback, négociation. | Salle d’entretien | P2 | portrait, coach_idle |
| Le Gardien des Consentements | Sécurité UX | Sécurité et consentement | Terminal-verrou sobre, lumineux, non policier. | Mode réel, permissions, actions sensibles. | Salle paramètres, modales | P0 | lock_idle, unlock, portrait |
| Drones Crawler | Machine | Ouvriers de la machine | Mini robots / araignées pixel art parcourant des câbles. | Visualiser scan, crawl, extraction. | Contrôle, radar | P1 | crawl_loop, carry_document |
| Recruteurs fantômes | Marché | Figures distantes du marché | Silhouettes derrière vitres, bulles email, badges HR. | Réponses, refus, entretiens et offres. | Journal, entretien | P2 | silhouette_set |
| Friction administrative | Obstacle | Obstacle systémique | Nuage de formulaires, tampons rouges, câbles emmêlés. | Erreurs, consentement manquant, conflits API. | Partout en cas de blocage | P0 | fx_error_cloud |


---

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


---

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


---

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


---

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


---

# Sheet: Backlog

| Backlog |  |  |  |  |  |  |
| --- | --- | --- | --- | --- | --- | --- |
| Spécification exploitable pour production UI/UX, game design et implémentation. |  |  |  |  |  |  |
|  |  |  |  |  |  |  |
| Priorité | Type | Bloc | Contenu | Pourquoi | Complexité | Owner |
| P0 | Core | App Shell | Session, state, consent, health, WebSocket. | Débloque toute l’interface. | High | Frontend |
| P0 | Core | HUD + Hall | Mode, readiness, alertes, onboarding. | Point d’entrée testable. | Medium | Frontend |
| P0 | Core | Salle contrôle | Worker status, pause, resume. | Machine visible. | Medium | Frontend |
| P0 | Gameplay | Radar + Scan | Commande scan + feedback. | Première action jouable. | Medium | Frontend/API |
| P0 | Gameplay | Salle de tri | Qualification + stats. | Première transformation métier. | Medium | Frontend/API |
| P1 | Gameplay | Quest Board | Cartes offres, filtres, détail. | Coeur utilisateur. | High | Frontend |
| P1 | Gameplay | Forge | CV, lettres, brouillons. | Production d’artefacts. | High | Frontend/API |
| P1 | Gameplay | Bureau campagnes | Dry run, envoi, erreurs SMTP. | Effet réel contrôlé. | High | Frontend/API |
| P1 | System | Journal | Notifications persistantes. | Lisibilité globale. | Medium | Frontend |
| P2 | System | Archives | Proof pack, exports, Sheets. | Défense administrative. | Medium | Frontend/API |
| P2 | Gameplay | Salle entretien | Simulation et feedback. | Progression compétences. | Medium | Frontend/API |
| P2 | World | Ville extérieure | Bâtiments futurs. | Vision long terme. | High | Art/Level Design |


---

# Sheet: Legend

| Legend |  |
| --- | --- |
| Spécification exploitable pour production UI/UX, game design et implémentation. |  |
|  |  |
| Code | Définition |
| P0 | Essentiel pour un MVP jouable et branché API |
| P1 | Important pour rendre le produit réellement satisfaisant |
| P2 | Extension structurante après première boucle jouable |
| Effet réel Oui | Nécessite consentement, dry run ou confirmation explicite |
| Effet réel Semi | Modifie les données locales ou prépare une action externe |
| LLM possible | Peut nécessiter confirm_llm_usage selon endpoint |


---
