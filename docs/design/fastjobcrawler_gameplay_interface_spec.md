<!-- Converted from fastjobcrawler_gameplay_interface_spec.docx for Codex readability. Keep the DOCX as the canonical formatted version. -->

> Superseded by `docs/design/fastjobcrawler_agentic_command_center_gameplay_spec.md`.
> This document is retained only as historical context. It must not be used as execution authority for
> the RPG Maker MZ lane because it predates the campaign-first, batch-first, exception-based correction.

| FASTJOBCRAWLER<br>Specification gameplay, interface et parcours utilisateur |
| --- |

Bâtiment FastJobCrawler

Mécaniques de jeu, UX, écrans, notifications et parcours implémentables

| Intention du document<br>Ce document transforme l'API FastJobCrawler en specification exploitable par une equipe produit, UI/UX et developpement. L'objectif n'est pas de plaquer une skin pixel art sur un dashboard, mais de definir une machine spatialisée, jouable, prudente et directement branchable sur les endpoints existants. |
| --- |

Source principale : api_reference.md - FastJobCrawler API Reference v1

Format cible : document Word importable dans Google Docs

Périmètre : couche game, workflow, onboarding, sources, opportunités, CV, candidatures, relances, analytics et exports

# Sommaire

1. Résumé d’implémentation

2. Vision produit et métaphore centrale

3. Mécaniques de jeu

4. Interface générale

5. Parcours utilisateur

6. Notifications et canaux d’information

7. Écrans détaillés

8. Modèle front-end conseillé

9. MVP implémentable

10. Gaps API utiles

11. Checklist d’implémentation

| Note Google Docs<br>Après import dans Google Docs, il est possible d'insérer un sommaire automatique via Insertion > Table des matières, car les niveaux de titres sont structurés. |
| --- |

# 1. Résumé d’implémentation

FastJobCrawler doit être traité comme une interface jouable d’autonomie réelle. Le joueur pilote un bâtiment-machine qui transforme des sources en opportunités, puis en candidatures, puis en relances, réponses, apprentissages et preuves administratives.

| Décision de conception centrale<br>L’API reste métier. Le front transforme les états métier en espace jouable. Les actions restent explicites. Les conséquences réelles restent toujours visibles. |
| --- |

| Élément | Décision UX | Conséquence d’implémentation |
| --- | --- | --- |
| Métaphore | Bâtiment-machine top-down | Chaque salle correspond à une famille d’endpoints. |
| Progression | Readiness + production réelle | La progression vient de données exploitables, pas de niveaux décoratifs. |
| Automatisation | Machine visible et contrôlable | Worker state, WebSocket events, journal et pause/reprise. |
| Sécurité | Rien de réel sans consentement | Modales sobres, flags explicites, dry-run par défaut pour actions sensibles. |
| Interface | Vue spatiale + inspecteur contextuel | Le joueur explore, sélectionne, comprend, agit, reçoit feedback. |
| MVP | Hub, radar, tri, quêtes, forge, campagnes, journal | Un premier bâtiment fonctionnel sans attendre tout le jeu-monde. |

## Principes non négociables

- Ne jamais cacher un effet réel derrière une métaphore de jeu.

- Toujours distinguer mode démo, mode réel, dry-run et action externe.

- Faire de /game/state la source compacte principale pour reconstruire l’état UI.

- Brancher chaque salle sur des endpoints réels, pas sur des animations décoratives.

- Utiliser les notifications comme un journal opérationnel, pas comme du bruit visuel.

# 2. Vision produit et métaphore centrale

Le bâtiment FastJobCrawler est la première brique jouable du projet : une usine de prospection professionnelle, installée dans une ville top-down plus large. Le joueur n’interagit pas avec des menus abstraits, mais avec des pièces et machines spécialisées.

| Zone | Métaphore | Fonction réelle |
| --- | --- | --- |
| Hall d’entrée | Accueil du joueur | Session, mode, onboarding, readiness. |
| Salle de contrôle | Cœur de la machine | Worker, workflow, pause, reprise, logs. |
| Radar | Détection du marché | Sources, scans, couverture, crawling. |
| Scanner | Tri des signaux faibles | Candidates, review, promotion. |
| Salle de tri | Filtre de pertinence | Qualification et rejet des openings. |
| Tableau des quêtes | Offres actionnables | Openings qualifiées et priorisées. |
| Forge | Production des artefacts | CV, lettres, brouillons. |
| Bureau des campagnes | Passage à l’action | Candidatures, dry-run, envoi. |
| Journal / boîte aux lettres | Retour du réel | Relances, réponses, feedback. |
| Salle d’entretien | Préparation tactique | Brief, simulation, salaire. |
| Archives | Preuves et reporting | Exports, proof-pack, Sheets. |
| Paramètres | Sécurité du système | Consentements, mode démo/réel. |

| Flux central<br><br>Sources -> Opportunités -> Qualification -> CV/lettres -> Candidatures -> Relances -> Réponses -> Feedback -> Amélioration |
| --- |

# 3. Mécaniques de jeu

## 3.1 Mécanique de l’espace

L’espace doit servir à rendre le système compréhensible. Chaque pièce indique implicitement le type de décision à prendre et le niveau de risque associé.

| Couche spatiale | Rôle | Implémentation UI |
| --- | --- | --- |
| Ville | Hub global du jeu-monde | Vue top-down extérieure, bâtiments futurs, accès au bâtiment FastJobCrawler. |
| Bâtiment | Carte fonctionnelle | Pièces spécialisées, objets interactifs, état visible des salles. |
| Panneaux contextuels | Écrans métier | Inspecteur, tableaux, formulaires, confirmations, détails. |

- Une pièce active doit être visuellement vivante : lumière, badge, animation, compteur.

- Une pièce bloquée doit afficher une cause : profil incomplet, permission manquante, worker occupé, configuration absente.

- La navigation doit rester : déplacement -> interaction -> panneau -> action -> retour à la pièce.

## 3.2 Mécanique du temps

| Temporalité | Ce qu’elle représente | Affichage attendu |
| --- | --- | --- |
| Temps de session | Interactions immédiates du joueur | Animations courtes, toasts, boutons, feedback tactile. |
| Temps de machine | Worker, cycles et étapes longues | Salle de contrôle, logs, progression, état running/idle. |
| Temps réel professionnel | Dates, relances, entretiens, réponses | Urgences, échéances, badges persistants. |
| Temps stratégique | Évolution sur jours/semaines | Analytics, tendances, taux, couverture, performance. |

## 3.3 Mécanique des objets

| Objet de jeu | Donnée API | États clés |
| --- | --- | --- |
| Badge joueur | Profile / game state | empty, partial, ready |
| Source radar | Source | pending, active, inactive |
| Signal scanner | Candidate | pending, accepted, rejected, promoted |
| Carte quête | Opening | discovered, qualified, rejected |
| Dossier entreprise | Company | brut, enrichi, prioritaire |
| CV forgé | CV document | generated, PDF available |
| Lettre | Application letter | missing, draft, updated |
| Candidature | Application | draft, queued, sent, interview, rejected, offer |
| Relance | Follow-up | due, pending, sent, maxed |
| Rapport preuve | Export / proof pack | ready, failed, requires consent |

## 3.4 Mécanique des actions

| Verbe jeu | Effet utilisateur | Endpoint ou famille |
| --- | --- | --- |
| Scanner | Chercher des offres et signaux | POST /game/commands/scan |
| Qualifier | Trier et scorer les offres | POST /game/commands/qualify |
| Forger | Produire CV, lettres, brouillons | POST /game/commands/build-drafts, /cv/generate |
| Inspecter | Lire un détail avant décision | GET /openings/{id}, /companies/{id} |
| Promouvoir | Transformer un signal en source | POST /candidates/{id}/promote |
| Envoyer | Déclencher une candidature réelle ou dry-run | POST /applications/{id}/send |
| Relancer | Créer ou envoyer une relance | POST /applications/{id}/followup |
| S’entraîner | Simuler un entretien | /interview/{id}/simulate |
| Exporter | Produire preuve ou tracker | /admin/exports, /admin/reporting/proof-pack |
| Synchroniser | Pousser vers Google Sheets | /admin/sheets/* |

## 3.5 Mécanique des règles

- Rien de réel sans consentement explicite : réseau, LLM, Sheets, données personnelles, envoi email.

- Mode démo jouable sans risque : toutes les boucles principales doivent être testables sans effet externe.

- Une machine à la fois : si le worker est occupé, les actions concurrentes sont désactivées et expliquées.

- Chaque action longue doit produire un état accepté/refusé, une animation de travail, un log et une notification finale.

- Les erreurs techniques doivent toujours être traduites en langage utilisateur avec le code repliable.

## 3.6 Mécanique de la compétence

La compétence doit correspondre à une capacité réelle à produire de meilleures candidatures. Elle ne doit pas être un niveau RPG décoratif.

| Axe | Source API | Effet jeu |
| --- | --- | --- |
| Profil complété | /profile, /game/state | Déverrouille une qualification fiable. |
| CV structuré | /cv/profile | Déverrouille la forge CV. |
| Compétences GitHub | /github/skills | Ajoute des preuves techniques. |
| Skill gaps | /profile/skill-gaps | Crée des objectifs d’apprentissage. |
| Feedback candidatures | /learning/feedback | Améliore la stratégie. |
| Simulation entretien | /interview/* | Prépare les réponses. |
| Company intelligence | /companies/{id}/intelligence | Améliore la personnalisation. |

## 3.7 Mécanique de la chance

La chance représente l’incertitude du réel : rendement des sources, qualité des offres, fraîcheur, concurrence, probabilité de réponse, erreurs réseau et configuration. Elle ne doit pas inventer un hasard artificiel.

| Concept réel | Traduction jeu | Exigence de transparence |
| --- | --- | --- |
| Source à haut rendement | Radar lumineux | Afficher rendement ou succès approximatif. |
| Offre très alignée | Carte quête dorée | Afficher les critères du score. |
| Réponse probable | Signal chaud | Présenter comme estimation, jamais certitude. |
| Source peu fiable | Bruit radar | Expliquer erreur, timeout, faible rendement. |
| Relance pertinente | Fenêtre d’opportunité | Afficher date et raison. |

# 4. Interface générale

| Structure d’écran<br>L’interface doit combiner une vue spatiale jouable et un inspecteur métier. Le joueur voit le bâtiment, sélectionne un objet, puis agit depuis un panneau clair qui explique les conséquences. |
| --- |

## 4.1 Layout desktop

| ┌────────────────────────────────────────────────────────────┐<br>│ Top bar : état machine | readiness | alertes | mode        │<br>├───────────────┬──────────────────────────────┬─────────────┤<br>│ Mini-map      │ Vue top-down du bâtiment      │ Inspecteur  │<br>│ Pièces        │ Personnage + objets interact. │ contexte    │<br>├───────────────┴──────────────────────────────┴─────────────┤<br>│ Journal court / événements / commandes disponibles          │<br>└────────────────────────────────────────────────────────────┘ |
| --- |

## 4.2 Layout mobile

| ┌──────────────────────────────┐<br>│ Top bar compacte             │<br>├──────────────────────────────┤<br>│ Vue top-down / pièce active   │<br>├──────────────────────────────┤<br>│ Action principale             │<br>├──────────────────────────────┤<br>│ Drawer : détails / journal    │<br>└──────────────────────────────┘ |
| --- |

## 4.3 Décomposition fonctionnelle

| Composant | Responsabilité | Données principales |
| --- | --- | --- |
| App Shell | Charge session, consentements, state, WebSocket. | /health, /game/session, /game/consent, /game/state |
| Map View | Affiche bâtiment, déplacements, objets, états des pièces. | /game/state + projections front |
| Inspector Panel | Détail de l’objet sélectionné et actions disponibles. | Endpoint métier selon objet |
| Command Bar | Actions rapides contextuelles. | Action map front |
| Notification Center | Toasts, badges, journal, modales. | WebSocket + /game/state + erreurs API |
| Room Panels | Écrans métier spécialisés. | Openings, applications, CV, sources, analytics |

## 4.4 Boucle de l’interaction

1. Observer : le joueur voit l’état du bâtiment, les compteurs et les pièces actives.

1. Choisir : il se déplace vers une pièce ou sélectionne une alerte.

1. Comprendre : l’inspecteur explique l’état, les préconditions et les conséquences.

1. Agir : il lance une action, idéalement via un verbe clair.

1. Voir le résultat : animation, log, notification, compteur mis à jour.

1. Décider du prochain pas : retour au bâtiment, action suivante ou correction d’un blocage.

## 4.5 Jutosité

| Action | Feedback visuel | Feedback informationnel |
| --- | --- | --- |
| Scan | Balayage radar, lignes lumineuses. | Nombre d’offres trouvées, erreurs source. |
| Qualification | Cartes tamponnées match/rejet. | Nouveaux qualifiés, rejetés, à revoir. |
| CV généré | Forge lumineuse, document qui sort. | Template, langue, offre liée. |
| Candidature prête | Dossier complet fermé par un sceau. | Dry-run ready ou blocages. |
| Envoi | Enveloppe vers la carte. | Destinataire, statut, éventuels problèmes. |
| Réponse | Journal qui s’ouvre, badge fort. | Réponse positive/négative/neutre à qualifier. |
| Erreur | Voyant rouge, terminal instable. | Cause humaine + code technique. |

## 4.6 Primitivité

Les gestes de base doivent être peu nombreux et réutilisables partout.

- Se déplacer

- Interagir

- Inspecter

- Sélectionner

- Lancer

- Confirmer

- Comparer

- Filtrer

- Revenir

- Marquer

# 5. Canaux d’information et notifications

| Canal | Rôle | Exemples |
| --- | --- | --- |
| Spatial | Comprendre la fonction par la pièce. | Radar = sources, forge = documents, archives = preuves. |
| Visuel | Statuts rapides. | Vert ok, orange à vérifier, rouge bloqué, violet LLM, doré prioritaire. |
| Textuel | Explication humaine. | La machine travaille déjà, SMTP non configuré, consentement requis. |
| Numérique | Suivi opérationnel. | Offres, qualifiées, brouillons, envoyées, réponses, relances. |
| Sonore/haptique | Renforcer les événements rares. | Réponse reçue, première candidature, erreur critique. |
| Journal | Historique persistant. | Scan terminé, CV généré, relance due, export produit. |

## 5.1 Priorités de notification

| Priorité | Exemples | Traitement UI |
| --- | --- | --- |
| Critique | Consentement manquant, SMTP absent, worker crash, export données personnelles. | Modale ou bannière persistante. |
| Importante | Relance due, réponse reçue, candidature prête, entretien à venir. | Badge + journal + toast. |
| Informative | Scan terminé, source ajoutée, CV généré, sync réussie. | Toast court + journal. |

## 5.2 Messages d’erreur humains

| Exemple<br><br>La machine ne peut pas envoyer cette candidature.<br>Cause : SMTP non configuré.<br>Code : SMTP_NOT_CONFIGURED<br><br>Actions proposées :<br>[Configurer SMTP] [Faire un dry-run] [Retour aux brouillons] |
| --- |

# 6. Parcours utilisateur

## 6.1 Parcours global

| Splash / health check<br>  -> Session : mode démo ou réel<br>  -> Consentements si réel<br>  -> Onboarding si profil incomplet<br>  -> Hub bâtiment<br>  -> Radar : scan<br>  -> Salle de tri : qualification<br>  -> Tableau des quêtes : opportunités<br>  -> Forge : CV + lettres<br>  -> Bureau campagnes : dry-run + envoi<br>  -> Journal : relances + réponses<br>  -> Learning / entretien / amélioration<br>  -> Archives : preuves + exports |
| --- |

## 6.2 Premier lancement

| Écran | Ce que l’utilisateur voit | API |
| --- | --- | --- |
| Splash | Logo, état API, bouton entrer. | GET /health, GET /game/session |
| Choix mode | Mode démo sans risque ou mode réel. | PUT /game/session |
| Consentements | Automatisation, envoi, données réelles. | GET/PUT /game/consent |
| Onboarding | Progression profil, étapes guidées. | /onboarding/progress, /onboarding/step/{step} |
| Hub | Bâtiment, pièces, readiness, action recommandée. | /game/state, /dashboard |

## 6.3 Parcours scan -> qualification -> quête

1. Le joueur entre dans le Radar.

1. Il voit sources actives, couverture, dernier scan, état machine.

1. Il lance Scanner.

1. La machine passe en running, le radar s’anime.

1. À la fin, une notification annonce les offres découvertes.

1. La Salle de tri devient active.

1. Le joueur lance Qualifier.

1. Les offres qualifiées apparaissent sur le Tableau des quêtes.

## 6.4 Parcours candidature

1. Le joueur ouvre une carte offre qualifiée.

1. L’inspecteur affiche score, entreprise, source, matching et actions.

1. Le joueur envoie l’offre vers la Forge.

1. La Forge génère ou associe un CV et une lettre.

1. Le Bureau des campagnes reçoit un brouillon.

1. Le joueur lance un dry-run.

1. Si le dry-run est prêt, l’interface affiche destinataire, sujet et problèmes éventuels.

1. En mode réel, l’envoi demande confirmation explicite.

1. Une candidature envoyée crée une entrée dans le journal et potentiellement une relance future.

## 6.5 Parcours relance et réponse

1. Le journal signale les relances dues.

1. Le joueur ouvre la candidature concernée.

1. Il génère ou écrit une relance.

1. Il confirme l’envoi si action réelle.

1. Une réponse reçue est classée positive, négative ou neutre.

1. Le feedback nourrit les métriques d’apprentissage.

1. Si réponse positive, la Salle d’entretien devient prioritaire.

## 6.6 Parcours archives et preuves

1. Le joueur ouvre les Archives.

1. Il choisit master tracker, shortlist, export CSV/JSON, proof pack ou sync Sheets.

1. L’interface affiche filtres, nombre de lignes et données sensibles concernées.

1. Les consentements requis sont demandés explicitement.

1. Le résultat est ajouté au journal avec chemin ou statut de synchronisation.

# 7. Écrans détaillés

| Écran / pièce | À afficher | Actions | API |
| --- | --- | --- | --- |
| Hall d’entrée | Readiness, profil, onboarding, mode courant. | Commencer onboarding, continuer, passer au bâtiment. | /game/session, /game/state, /onboarding/progress |
| Salle de contrôle | État machine, étape courante, dernier run, logs. | Pause, reprise, voir détails, ouvrir analytics. | /workflow/status, /workflow/runs/latest, /game/commands/pause |
| Radar | Sources, couverture, dernier scan, sources actives. | Scanner, voir sources, dry-run si nécessaire. | /sources, /game/commands/scan, /admin/sources/readiness |
| Scanner | Candidates détectées, confiance, promotable/rejected/promoted. | Accepter, rejeter, promouvoir, bulk promote. | /candidates, /candidates/{id}/promote |
| Salle de tri | Queue, matched, rejected, taux. | Qualifier, inspecter rejetés, ajuster profil. | /qualification/* |
| Tableau des quêtes | Offres qualifiées, scores, filtres. | Inspecter, forger, rejeter, voir entreprise. | /openings, /companies |
| Forge | CV profile, CV documents, lettres, brouillons. | Générer CV, télécharger PDF, créer lettre. | /cv/profile, /cv/generate, /cv/documents |
| Bureau campagnes | Applications par statut, dry-run, envoi. | Créer, modifier, dry-run, envoyer. | /applications, /applications/{id}/send |
| Journal | Événements, relances, réponses, feedback. | Relancer, classer réponse, enregistrer feedback. | /followup, /learning/feedback |
| Salle d’entretien | Sessions à venir, techniques, simulation. | Planifier, simuler, répondre, feedback. | /interview/* |
| Archives | Exports, proof packs, Sheets. | Exporter, synchroniser, générer preuve. | /admin/exports, /admin/reporting, /admin/sheets |
| Paramètres | Mode, consentements, runtime, LLM, Sheets. | Changer mode, activer permissions, vérifier config. | /game/consent, /settings |

## États d’écran transversaux

| État | Affichage | Actions proposées |
| --- | --- | --- |
| Vide | Installation fraîche, aucun profil ou source. | Onboarding, mode démo, importer profil, configurer sources. |
| Partiel | Profil incomplet ou config manquante. | Compléter profil, scanner quand même, voir blocages. |
| Prêt | Profil utilisable, machine idle. | Scanner, qualifier, ouvrir quêtes. |
| Machine active | Top bar animée, étape courante, logs. | Consulter, pause, attendre, ouvrir contrôle. |
| Erreur | Cause humaine + code technique. | Action corrective, dry-run, retour. |

# 8. Modèle front-end conseillé

Le front peut éviter beaucoup de complexité en construisant une couche de projection UI à partir des endpoints existants, au lieu de mélanger directement les composants visuels avec les réponses API brutes.

## 8.1 Entité UI générique

| type GameObject = {<br>  id: string | number;<br>  type: 'player' | 'source' | 'candidate' | 'opening' | 'company' | 'cv_document' | 'application' | 'followup' | 'interview' | 'export' | 'permission';<br>  label: string;<br>  status: string;<br>  score?: number;<br>  urgency?: 'none' | 'low' | 'medium' | 'high' | 'critical';<br>  room: string;<br>  apiRef: { endpoint: string; method: string };<br>  availableActions: GameAction[];<br>  lastUpdatedAt?: string;<br>}; |
| --- |

## 8.2 Action UI générique

| type GameAction = {<br>  id: string;<br>  label: string;<br>  verb: 'scan' | 'qualify' | 'forge' | 'inspect' | 'promote' | 'send' | 'followup' | 'export' | 'sync' | 'pause' | 'resume';<br>  risk: 'safe' | 'local_write' | 'external_effect';<br>  requiresConsent?: string[];<br>  disabledReason?: string;<br>  dryRunAvailable?: boolean;<br>}; |
| --- |

## 8.3 Projection des pièces

| Pièce | État calculé depuis | Badge prioritaire |
| --- | --- | --- |
| Radar | /game/state, /dashboard, /sources | Sources actives, scan possible, erreurs sources. |
| Salle de tri | /qualification/summary | Queue > 0, matched récents. |
| Tableau des quêtes | /openings?status=qualified | Nouvelles offres qualifiées. |
| Forge | /cv/profile, /cv/documents, /applications | CV manquants, lettres à générer. |
| Campagnes | /applications | Drafts, blocked, sent, SMTP absent. |
| Journal | /applications, /learning/feedback | Relances dues, réponses, feedback à saisir. |
| Archives | /admin/reporting/* | Exports disponibles, preuves à produire. |

# 9. MVP implémentable

Le premier MVP doit prouver la boucle jouable complète sans attendre toutes les pièces avancées.

| Priorité | Écran | Objectif |
| --- | --- | --- |
| P0 | App Shell | Brancher health, session, consent, game state. |
| P0 | Hub bâtiment | Afficher pièces, compteurs et états. |
| P0 | Salle de contrôle | Voir worker, pause, reprise. |
| P0 | Radar | Lancer scan et recevoir feedback. |
| P0 | Salle de tri | Lancer qualification. |
| P0 | Tableau des quêtes | Lister offres qualifiées et détails. |
| P1 | Forge | Générer CV et brouillons. |
| P1 | Campagnes | Voir drafts, dry-run, envoi réel protégé. |
| P1 | Journal | Notifications persistantes et relances. |
| P2 | Archives | Exports et proof pack. |
| P2 | Salle entretien | Préparation et simulation. |

## Boucle MVP minimale

| Mode démo/réel -> profil prêt -> scan -> qualify -> opening detail -> generate CV/draft -> dry-run -> send/pending -> journal |
| --- |

# 10. Gaps API utiles

L’API actuelle permet déjà un MVP. Ces endpoints rendraient le front plus simple et plus propre à moyen terme.

| Endpoint proposé | Rôle | Priorité |
| --- | --- | --- |
| GET /game/events | Historique récent des événements jeu. | P1 |
| GET /game/rooms | État calculé des pièces : locked, active, warning, critical. | P1 |
| GET /game/actionability | Meilleures actions recommandées selon l’état réel. | P1 |
| GET /game/notifications | Notifications persistantes classées par priorité. | P1 |
| POST /game/commands/full-cycle | Chaîne scan -> qualify -> build drafts, contrôlée et dry-runable. | P2 |
| GET /game/object/{type}/{id} | Projection homogène pour l’inspecteur. | P2 |

# 11. Checklist d’implémentation

## Architecture front

- Créer une couche apiClient typée, séparée des composants visuels.

- Créer une couche gameProjection qui transforme réponses API en rooms, objects, actions, notifications.

- Faire de /game/state le point de synchronisation principal.

- Brancher les WebSocket events sur Notification Center et room badges.

- Prévoir un mode degraded si certains endpoints échouent.

## UX

- Chaque écran doit afficher une action principale claire.

- Chaque action sensible doit indiquer l’effet réel avant confirmation.

- Chaque erreur doit avoir une cause humaine, un code technique et une action corrective.

- Les compteurs doivent être visibles sans ouvrir les détails.

- Le mobile doit fonctionner sans hover, uniquement avec tap, drawer et gros boutons.

## Sécurité et confiance

- Dry-run visible et valorisé avant envoi ou export.

- Consentements séparés : données réelles, automatisation, envoi, réseau, LLM, Sheets, export données personnelles.

- Journal persistant pour rendre les actions auditées.

- Aucun envoi automatique silencieux.

- Toujours afficher le destinataire et le contenu avant un envoi réel.

| Conclusion<br>FastJobCrawler ne doit pas être un dashboard avec une couche graphique. Il doit devenir une machine spatialisée : chaque salle rend une partie de l’automatisation compréhensible, chaque action correspond à une opération contrôlée, et le joueur garde toujours la maîtrise des effets réels. |
| --- |
