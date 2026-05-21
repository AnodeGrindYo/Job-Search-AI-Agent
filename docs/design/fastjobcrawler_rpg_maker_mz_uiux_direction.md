<!-- Converted from fastjobcrawler_rpg_maker_mz_uiux_direction.docx for Codex readability. Keep the DOCX as the canonical formatted version. -->

> Superseded by `docs/design/fastjobcrawler_rpg_maker_mz_agentic_uiux_direction.md`.
> This document is retained only as historical context. It must not be used as execution authority for
> the RPG Maker MZ lane because it predates the industrial agentic command-center correction.

FastJobCrawler — Direction UI/UX jeu vidéo

Personnages, scènes, menus, parcours et spécification d’interface implémentable

Document de travail UI/UX — version exploitable pour direction artistique, game design et implémentation front

# 1. Intention de direction

| Positionnement<br>FastJobCrawler ne doit pas devenir un dashboard pixel art. Il doit être une interface jouable d’autonomie réelle : un bâtiment-machine où chaque salle transforme une opération métier en action lisible, contrôlée et satisfaisante. |
| --- |

Le joueur explore un bâtiment FastJobCrawler en vue de dessus, proche des premiers Pokémon ou Zelda, mais avec une logique de simulation productive. Les pièces représentent les modules de l’API : sources, qualification, CV, candidatures, relances, entretiens, preuves et consentements.

La couche Game Layer de l’API sert de colonne vertébrale : elle expose la session, le mode démo/réel, les consentements, l’état compact du jeu et les commandes scan, qualify, build-drafts, pause et resume.

Le ton visuel doit mélanger bureau administratif, atelier d’automatisation, satire corporate et machine bricolée. L’humour existe, mais il ne doit jamais rendre flou ce qui a un effet réel.

| Règle d’or UI<br>Tout élément de décor important doit correspondre à une donnée, un état ou une action. Une lampe, une porte verrouillée, une machine animée ou une enveloppe rouge doit toujours signifier quelque chose. |
| --- |

# 2. Principes directeurs

| Principe | Application concrète |
| --- | --- |
| Spatialiser le système | Les modules ne sont pas des pages abstraites mais des salles. Le joueur comprend le produit en se déplaçant. |
| Rendre les effets réels explicites | Tout envoi, export, accès réseau ou usage LLM est annoncé, prévisualisé et confirmé. |
| Unifier métier et jeu | Une offre est une quête, un brouillon est un artefact, une source est un signal radar, mais les données réelles restent visibles. |
| Prioriser la lisibilité | Pixel art oui, bruit visuel non. Les statuts doivent être compréhensibles en une seconde. |
| Récompenser la progression utile | Les effets juteux célèbrent les transformations réelles : profil prêt, CV généré, candidature envoyée, réponse reçue. |
| Préserver le contrôle | La machine peut automatiser, mais le joueur doit pouvoir pause, inspecter, dry-run et reprendre. |

# 3. Personnages et rôles

Les personnages doivent servir l’interface. Ils incarnent les modules du système, guident les actions et rendent les erreurs moins abstraites. Chaque personnage doit exister en version sprite fixe, portrait UI et, si nécessaire, animation courte.

| Personnage | Rôle | Direction visuelle | Fonction UX | Lieu | Notes |
| --- | --- | --- | --- | --- | --- |
| Avatar joueur / joueuse | Personnage principal customisable | Silhouette lisible en pixel art, habits sobres de bureau hackés par des détails personnels. | Point d’ancrage émotionnel. Le joueur pilote sa reconquête d’autonomie. | Toutes les salles | Doit rester neutre, expressif, facilement animable. |
| Bud, CEO mascotte | Poulpe orange absurdiste | Petit poulpe orange dans un bocal, badge CEO, parfois posé sur un clavier. | Mascotte décalée. Humanise l’interface sans infantiliser. | Hall, salle de contrôle, écrans de succès | Peut commenter les réussites et erreurs avec humour discret. |
| Le Concierge Système | Guide du bâtiment | Employé d’accueil pixel art, visage fatigué mais bienveillant, tablette rétro. | Tutoriel, onboarding, explications des permissions. | Hall d’entrée | Doit expliquer clairement les effets réels, sans lore opaque. |
| L’Analyste Radar | Responsable des sources | Personnage avec casque, écrans verts/bleus, café froid, câbles partout. | Explique les sources, candidates, scans et rendement. | Radar / Scanner | Doit rendre la découverte web visuelle et compréhensible. |
| La Forgeronne CV | Spécialiste documents | Tenue bureau + tablier de forge, imprimante qui crache des CV lumineux. | Transforme les offres en CV, lettres et brouillons. | Forge documentaire | Métaphore centrale : documents produits comme artefacts. |
| Le Messager SMTP | Agent d’envoi | Employé nerveux près d’un convoyeur d’enveloppes, voyant rouge si SMTP absent. | Dry run, préflight, envoi réel, erreurs SMTP. | Bureau des campagnes | Doit rendre l’envoi sérieux et contrôlé. |
| L’Archiviste des preuves | Gardien des exports | Personnage calme, classeurs, tampons, coffre-fort, terminal Sheets. | Exports, proof pack, master tracker, preuves administratives. | Archives | Incarnation de la défense administrative. |
| La Coach Entretien | Préparation orale | Coach sobre, tableau blanc, chaises face à face, chronomètre. | Brief entreprise, simulation, feedback, négociation salaire. | Salle d’entretien | Ton encourageant mais exigeant. |
| Le Gardien des Consentements | Sécurité et consentement | Personnage ou terminal-verrou, sobre, non policier, lumineux. | Mode réel, permissions, actions sensibles. | Salle paramètres, modales sensibles | Doit empêcher les actions irréversibles sans dramatiser. |
| Drones Crawler | Ouvriers de la machine | Mini robots ou petites araignées pixel art parcourant des câbles. | Visualiser les tâches automatiques : scan, crawl, extraction. | Salle de contrôle, radar | Animations courtes et lisibles, pas trop envahissantes. |
| Recruteurs fantômes | Figures distantes du marché | Silhouettes derrière des vitres, bulles email, badges HR. | Représenter réponses, refus, entretiens et offres. | Boîte aux lettres, salle entretien | Pas des ennemis caricaturaux : ils matérialisent le marché. |
| Friction administrative | Obstacle systémique | Nuage de formulaires, tampons rouges, câbles emmêlés. | Erreurs, consentement manquant, données incomplètes, conflits API. | Partout en cas de blocage | Doit être compréhensible : toujours afficher la cause concrète. |

# 4. Scènes, décors et disposition

Chaque scène est une pièce fonctionnelle. La carte doit être compacte, lisible et réutilisable sur desktop comme mobile. Les objets interactifs doivent être visibles sans chasse au pixel.

| Scène | Fonction | Décor / disposition | Interactions | API / état | Intention UX |
| --- | --- | --- | --- | --- | --- |
| Ville extérieure | Hub top-down | Rues pixel art, panneaux absurdes, bâtiments évolutifs. Le bâtiment FastJobCrawler est visible dès le début. | Entrer dans FastJobCrawler, voir bâtiments futurs. | État de session, mode démo/réel | La ville dit que le projet dépasse la recherche d’emploi. |
| Façade FastJobCrawler | Transition bâtiment | Bureau hybride : startup bricolée, centre administratif, usine miniature. Enseigne temporaire assumée. | Entrer, voir état machine en façade. | /game/session, /game/state | La façade peut afficher machine idle/running/error. |
| Hall d’entrée | Accueil / onboarding | Comptoir, plan du bâtiment, panneaux “profil”, “mode”, “permissions”. | Commencer onboarding, choisir mode, voir readiness. | /onboarding/progress, /profile, /game/state | Première salle, doit être rassurante. |
| Salle de contrôle | Coeur de machine | Grand tapis roulant central, écrans workflow, boutons pause/reprise. | Voir worker, démarrer/reprendre/pause, consulter logs. | /workflow/status, /game/commands/pause, /game/commands/resume | Le joueur doit comprendre si la machine travaille. |
| Radar des sources | Découverte marché | Ecrans radar, antennes, cartes de domaines, signaux lumineux. | Scanner, inspecter sources, voir couverture. | /sources, /admin/sources/readiness, /game/commands/scan | Animation de balayage pendant scan. |
| Scanner des candidates | Validation de nouvelles sources | Table d’analyse avec URLs capturées, jauges confidence/LLM. | Accepter, rejeter, promouvoir candidates. | /candidates, /candidates/{id}/promote | Doit éviter le côté tableur brut. |
| Salle de tri | Qualification | Convoyeur de cartes d’offres vers trois bacs : match, rejet, à revoir. | Lancer qualification, consulter stats. | /qualification/summary, /qualification/stats, /game/commands/qualify | Métaphore très lisible. |
| Tableau des quêtes | Opportunités qualifiées | Grand panneau mural avec cartes d’offres, filtres par score, remote, fraîcheur. | Inspecter offre, choisir quête, passer à la forge. | /openings, /openings/{id}, /companies/{id} | L’écran central du produit côté utilisateur. |
| Forge documentaire | CV et lettres | Imprimantes, enclumes bureau, modèles suspendus, documents lumineux. | Générer CV, lettre, brouillon, PDF. | /cv/profile, /cv/generate, /cv/documents, /workflow/artifacts/generate-letters | Le rendu doit donner envie sans cacher l’automatisation. |
| Bureau des campagnes | Envoi et suivi | Bureaux, convoyeur d’enveloppes, terminal préflight, voyant SMTP. | Dry run, envoyer, bloquer, consulter issues. | /applications, /applications/{id}/send | Zone la plus sensible : UX claire et prudente. |
| Boîte aux lettres / journal | Réponses et relances | Mur d’enveloppes, journal ouvert, horloge de relance. | Voir relances dues, réponses, feedback. | /applications, /applications/{id}/followup, /learning/feedback | Notifications persistantes et priorisées. |
| Salle d’entretien | Préparation active | Table, tableau blanc, chrono, miroir de simulation. | Brief, simulation, feedback, salary prep. | /interview/* | Doit ressembler à un mini-jeu conversationnel sobre. |
| Archives et preuves | Défense administrative | Classeurs, coffre, machine à tampons, terminal Sheets. | Exporter CSV/JSON, proof pack, sync Sheets. | /admin/exports/*, /admin/reporting/*, /admin/sheets/* | Pièce stratégique : preuves, traçabilité, sérénité. |
| Salle paramètres / consentements | Permissions réelles | Salle calme, panneaux juridiques lisibles, interrupteurs physiques. | Activer réel, automation, send, real data. | /game/consent, /settings | Pas de dark pattern. Le joueur doit comprendre. |

# 5. Disposition spatiale recommandée

| Plan macro du bâtiment<br>Le hall est au centre bas. La salle de contrôle est au centre. Les pièces de production suivent une boucle gauche -> haut -> droite : Radar, Scanner, Salle de tri, Quest Board, Forge, Campagnes, Journal. Les salles Archives, Entretien et Paramètres sont accessibles depuis le hub central. |
| --- |

| Zone | Pièces | Raison UX |
| --- | --- | --- |
| Entrée / bas | Hall, onboarding, mode, consentement initial | Toujours accessible. Sert de retour sûr. |
| Centre | Salle de contrôle | Coeur de la machine, visible depuis presque partout. |
| Aile gauche | Radar, Scanner | Découverte et expansion des sources. Couleurs froides, mouvement de balayage. |
| Nord | Salle de tri, Quest Board | Décision et priorisation. Beaucoup de cartes, filtres simples. |
| Aile droite | Forge, Bureau campagnes | Production et action réelle. Couleurs plus chaudes, machines documentaires. |
| Sud-est | Boîte aux lettres, Journal | Suivi, relances, réponses. Notification persistante. |
| Sous-sol / annexe | Archives et preuves | Calme, robuste, administratif mais satisfaisant. |
| Salle séparée | Paramètres / consentements | Sobriété maximale. Aucune ambiguïté. |

# 6. Menus, HUD et composants UI

L’interface doit fonctionner comme une surcouche claire au-dessus de la carte. Les menus ne doivent pas casser la métaphore spatiale, sauf pour les opérations sensibles où la clarté prime sur l’immersion.

| Menu / composant | Moment | Contenu | Comportement UX | Dépendances API |
| --- | --- | --- | --- | --- |
| HUD principal | Permanent | Mode démo/réel, état machine, readiness, alertes, relances dues. | Toujours visible. Ne pas masquer la carte. | /game/state, /dashboard |
| Inspecteur contextuel | Sélection objet | Détail objet, statut, score, action principale, actions secondaires. | Panneau droit desktop, bottom sheet mobile. | Tous endpoints détail |
| Menu pause | Pause jeu | Reprendre, paramètres, consentements, accessibilité, quitter. | Doit aussi permettre pause worker si actif. | /game/commands/pause |
| Terminal Radar | Pièce radar | Sources actives, rendement, scan, coverage. | Table lisible + cartes de sources. | /sources, /game/commands/scan |
| Quest Board | Offres qualifiées | Cartes d’offres filtrables, tri score/fraîcheur/remote. | Priorité aux cartes, pas au tableau brut. | /openings |
| Forge Panel | Documents | CV profile, génération, lettres, PDF, brouillons. | Afficher les manques avant action. | /cv/*, /workflow/artifacts/* |
| Préflight envoi | Avant email réel | Destinataire, sujet, documents, issues, dry run, consentement. | Dernière barrière avant effet externe. | /applications/{id}/send |
| Journal notifications | Global | Historique filtrable : succès, erreur, action requise, réponse. | Accessible depuis HUD et boîte aux lettres. | WebSocket + /game/state |
| Consentement modal | Action sensible | Ce qui va se passer, données utilisées, permissions requises. | Bloquant, clair, sans esthétique anxiogène. | /game/consent |
| Archive/export panel | Preuve | Filtres, aperçu lignes, consentement data export, résultat. | Pas d’export opaque. | /admin/reporting/* |

# 7. Parcours utilisateur et enchaînements

| Parcours | Enchaînement écran | Résultat attendu | API |
| --- | --- | --- | --- |
| Premier lancement | Splash -> mode -> consentement -> onboarding -> hall | Le joueur teste en démo ou passe au réel. | GET /health, GET/PUT /game/session, GET/PUT /game/consent |
| Scan marché | Hub -> Radar -> Scanner -> résultat -> Salle de tri | Le joueur transforme sources en offres découvertes. | POST /game/commands/scan |
| Qualification | Salle de tri -> lancer qualification -> Quest Board | Les offres deviennent quêtes pertinentes ou rejetées. | POST /game/commands/qualify |
| Candidature ciblée | Quest Board -> Détail offre -> Forge -> Bureau campagnes | Offre qualifiée devient dossier prêt. | /openings/{id}, /cv/generate, /applications |
| Envoi prudent | Bureau campagnes -> dry run -> confirmation -> envoi | Action réelle seulement après préflight et consentement. | /applications/{id}/send?dry_run=true/false |
| Relance | Journal -> candidature sent -> followup -> notification | Maintenir pression douce sans spam. | /applications/{id}/followup |
| Entretien | Réponse positive -> Salle entretien -> simulation -> feedback | Transformer opportunité en préparation concrète. | /interview/* |
| Preuve administrative | Archives -> filtres -> preview -> consentement -> proof pack | Produire preuve exploitable hors jeu. | /admin/reporting/proof-pack |

# 8. Notifications et feedback

Les notifications doivent être hiérarchisées. Une réponse reçue ou une action réelle bloquée ne doit pas avoir le même poids visuel qu’un scan terminé.

| Type | Exemple | Canal | Durée | Priorité |
| --- | --- | --- | --- | --- |
| Info | Scan terminé | Toast + entrée journal | 3s + historique | Bas |
| Succès | CV généré | Animation forge + badge | 5s + historique | Moyen |
| Action requise | Profil incomplet | Badge salle + carte tâche | Persistant | Haut |
| Sensible | Envoi réel demandé | Modale consentement | Bloquant | Critique |
| Erreur | SMTP non configuré | Alerte rouge + action proposée | Persistant | Critique |
| Opportunité | Nouvelle offre très pertinente | Carte dorée + son discret | Persistant jusqu’à vue | Haut |
| Rappel | Relance due aujourd’hui | Badge journal + toast | Persistant | Haut |
| Réponse | Réponse détectée | Notification forte + journal ouvert | Persistant | Critique positive |

# 9. États UX globaux

| État | Condition | UI visible | Action proposée |
| --- | --- | --- | --- |
| Fresh install | Pas de profil, pas de données | Hall + onboarding | Commencer en démo, importer CV, configurer profil |
| Demo ready | Mode démo actif | Bâtiment jouable avec données fictives | Scanner, qualifier, forger pour comprendre |
| Profile partial | Profil incomplet | Badges verrouillés sur Forge/Qualification fiable | Compléter profil ou continuer avec avertissement |
| Ready | Profil exploitable | Toutes salles de base ouvertes | Scanner, qualifier, forger |
| Machine running | Worker actif | Salle contrôle animée, boutons incompatibles désactivés | Observer, pause, consulter logs |
| Blocked consent | Permission manquante | Modal claire, porte verrouillée | Lire, activer permission ou annuler |
| External action pending | Envoi/export/sync demandé | Préflight + confirmation | Dry run, confirmer, annuler |
| Error | API error / SMTP / conflict | Alerte lisible + code repliable | Action corrective proposée |

# 10. Direction artistique UI

- Vue top-down pixel art, grille lisible, collisions claires, objets interactifs légèrement mis en valeur.

- Ambiance : bureau administratif + usine d’automatisation + satire corporate + refuge personnel.

- Palette : fonds sombres bleutés/gris, accents verts pour OK, orange pour action requise, rouge pour blocage, violet pour IA/LLM, doré pour opportunité prioritaire.

- Les personnages doivent être des employés de bureau stylisés, pas des héros fantasy. Le fantastique vient des machines, des documents et de l’absurdité du système.

- Le texte doit rester parfaitement lisible. Pas de police trop décorative pour les données métier.

- Les animations doivent être courtes, informatives et contrôlées : pas de clignotement permanent inutile.

# 11. Composants clés à designer

| Composant | Données visibles | Où | Règle UX |
| --- | --- | --- | --- |
| Carte offre | Titre, entreprise, score, remote, contrat, fraîcheur, source, statut | Quest Board | Doit donner envie d’inspecter sans masquer les critères. |
| Carte source | Nom, type, statut, yield, success rate, openings count | Radar | Plus une source est utile, plus elle est lumineuse. |
| Carte candidate | URL, domaine, confidence, LLM score, promotable, review status | Scanner | Décision rapide : accepter, rejeter, promouvoir. |
| Document artefact | CV, lettre, version, langue, template, PDF | Forge | Doit ressembler à une production concrète. |
| Candidature dossier | Offre/entreprise, statut, channel, CV, lettre, next follow-up | Campagnes | Préflight et suivi doivent être évidents. |
| Notification persistante | Type, priorité, source, action | HUD / Journal | Doit guider le prochain pas. |
| Modal consentement | Action, conséquence, données, permission, choix | Global | Jamais ambiguë, jamais manipulatrice. |
| Panneau logs machine | Step, status, duration, error | Salle contrôle | Lisible par non-dev, avec détails techniques repliables. |

# 12. Backlog UI priorisé

| Priorité | Bloc | Contenu | Pourquoi |
| --- | --- | --- | --- |
| P0 | App Shell | Session, state, consent, health, WebSocket. | Débloque toute l’interface. |
| P0 | HUD + Hall | Mode, readiness, alertes, onboarding. | Point d’entrée testable. |
| P0 | Salle contrôle | Worker status, pause, resume. | Machine visible. |
| P0 | Radar + Scan | Commande scan + feedback. | Première action jouable. |
| P0 | Salle de tri | Qualification + stats. | Première transformation métier. |
| P1 | Quest Board | Cartes offres, filtres, détail. | Coeur utilisateur. |
| P1 | Forge | CV, lettres, brouillons. | Production d’artefacts. |
| P1 | Bureau campagnes | Dry run, envoi, erreurs SMTP. | Effet réel contrôlé. |
| P1 | Journal | Notifications persistantes. | Lisibilité globale. |
| P2 | Archives | Proof pack, exports, Sheets. | Défense administrative. |
| P2 | Salle entretien | Simulation et feedback. | Progression compétences. |
| P2 | Ville extérieure | Bâtiments futurs. | Vision long terme. |

# 13. Anti-patterns à éviter

- Faire un simple dashboard avec sprites décoratifs autour.

- Cacher les effets réels derrière des verbes trop ludiques.

- Mettre des animations partout, au point de nuire à la lisibilité.

- Rendre les consentements confus ou trop “gamifiés”.

- Confondre progression de jeu et score social anxiogène.

- Afficher des tables API brutes sans couche de cartes, filtres et priorisation.

- Créer des PNJ bavards qui ralentissent l’action au lieu de guider.

# 14. Résultat attendu

| Cible finale<br>Le joueur doit sentir qu’il pilote une machine concrète qui travaille pour lui. Chaque salle doit répondre à une question simple : qu’est-ce que je peux comprendre ici, qu’est-ce que je peux améliorer, qu’est-ce que je peux lancer, et qu’est-ce qui aura un effet réel ? |
| --- |
