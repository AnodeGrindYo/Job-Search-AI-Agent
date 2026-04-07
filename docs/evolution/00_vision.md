# 00 — Vision produit

## Constat de départ

Le marché de l'emploi est structurellement déséquilibré en faveur des employeurs.
Le candidat moyen ne sait pas rédiger un CV percutant, ne connaît pas les
techniques d'entretien, n'a pas le temps de chercher massivement, et subit un
rapport de force asymétrique. Les outils existants (LinkedIn, Indeed, etc.) sont
des vitrines passives qui demandent un travail manuel considérable et ne
résolvent aucun de ces problèmes fondamentaux.

FastJobCrawler est aujourd'hui un moteur de prospection emploi local-first
fonctionnel mais exclusivement piloté en CLI. Il **découvre** et **analyse** mais
ne **candidature pas**. Il ne génère pas de CV, ne prépare pas aux entretiens,
ne remplit pas les formulaires, ne relance pas. Il laisse le candidat seul face
à toute la complexité du processus.

Problèmes fondamentaux :

1. **Passif** — Le système trouve des offres mais ne postule pas. L'utilisateur doit tout faire à la main.
2. **Incomplet** — Pas de génération de CV, pas de coaching entretien, pas d'assistance aux démarches
3. **Opaque** — On ne voit pas ce que l'agent fait en temps réel
4. **Non scalable** — Impossible de couvrir toutes les offres pertinentes dans le monde
5. **Non mobile** — Impossible de suivre depuis un smartphone
6. **Personnel** — Utilisable uniquement par un développeur, pas par n'importe qui

## Vision cible

Transformer FastJobCrawler en **la plateforme qui rend le pouvoir aux
travailleurs** — un système autonome qui prend en charge l'intégralité
du processus d'emploi pour n'importe qui, du candidat le plus démuni
au salarié en veille :

- Il **génère le meilleur CV possible** pour chaque offre, optimisé ATS,
  parfaitement présenté, même si l'utilisateur ne sait pas rédiger un CV
- Il **postule massivement et automatiquement** partout dans le monde
- Il **prépare aux entretiens** avec coaching IA personnalisé
- Il **remplit les formulaires** de candidature automatiquement
- Il **gère toutes les démarches** que le candidat ne sait pas faire
- Il **apprend de lui-même** ce qu'il ne sait pas encore faire

L'ambition finale : créer une compétition entre les entreprises qui tire
les salaires vers le haut et rééquilibre le rapport de force en faveur
des travailleurs. Si chaque salarié peut trouver un meilleur poste à
tout moment, sans effort, le pouvoir change de camp.

### 1. Visibilité totale en temps réel

L'utilisateur voit **tout** ce que l'agent fait, au moment où il le fait :
- Quelles sources sont crawlées, avec quel résultat
- Quelles entreprises sont analysées par le LLM
- Quels scores sont attribués et pourquoi
- Quelles lettres de motivation sont générées
- Quel est l'état exact de chaque candidature
- Combien d'offres sont apparues / disparues depuis la dernière exécution

### 2. Contrôle interactif des workflows

L'utilisateur peut **intervenir en temps réel** :
- Mettre en pause / reprendre l'autopilot
- Prioriser une entreprise ou une offre
- Marquer une candidature comme envoyée, relancée, refusée
- Forcer le recrawl d'une source
- Ajuster les scores manuellement
- Blacklister une entreprise ou une source
- Ajouter manuellement une entreprise ou une offre
- Lancer un cycle spécifique (seulement crawl, seulement lettres, etc.)

### 3. Machine d'emploi complète

Le système ne « recommande » pas — il **agit**. L'ambition n'est pas un "Top 10"
consultatif mais une automatisation totale de l'intégralité du parcours emploi :

#### 3a. Génération automatique de CV optimisés

Pour chaque offre, le système génère un CV sur mesure :
- **Adapté à l'offre** : compétences réordonnées, expériences reformulées,
  mots-clés de l'annonce intégrés pour passer les filtres ATS
- **Parfaitement présenté** : PDF professionnel, typographie soignée,
  mise en page optimisée pour la lecture humaine ET les parsers ATS
- **Multi-version** : un CV par offre, pas un CV générique
- **Accessible à tous** : même si l'utilisateur n'a jamais fait de CV,
  le système construit le document à partir de son profil et de ses
  expériences brutes (questions/réponses guidées)
- **Multi-langue** : CV en français, anglais, ou toute langue requise

#### 3b. Candidature massive automatisée

- **Postule partout** où les contraintes utilisateur sont respectées, dans le monde entier
- **Remplit automatiquement les formulaires** sur toutes les plateformes
  (LinkedIn, Indeed, Glassdoor, sites carrière, formulaires web)
- **Adapte chaque candidature** au poste (lettre sur mesure + CV dédié)
- **Optimise la rémunération** : cible les offres les mieux payées en priorité
- **Minimise les contacts interpersonnels** : automatise tout ce qui peut l'être
- **Utilise le projet lui-même** comme preuve de compétence si pertinent

#### 3c. Coaching entretien par IA

Quand un entretien est décroché, le système prépare le candidat :
- **Simulation d'entretien** : l'IA joue le recruteur, pose les questions
  probables basées sur l'offre, le secteur, et l'entreprise
- **Techniques comportementales** : méthode STAR, mirroring, storytelling,
  gestion du stress, négociation salariale
- **Recherche entreprise** : fiches complètes sur l'entreprise (culture,
  valeurs, questions probables, pièges à éviter)
- **Feedback personnalisé** : après chaque simulation, analyse des réponses
  avec suggestions d'amélioration
- **Bibliothèque de techniques** : accès à un corpus de bonnes pratiques
  (auto-appris et curé)

#### 3d. Assistance complète aux démarches

Le système gère tout ce que le candidat ne sait pas faire :
- **Aide administrative** : contrats, démarches Pôle Emploi / France Travail,
  obligations légales, droits du candidat
- **Négociation salariale** : scripts de négociation, benchmarks salariaux,
  tactiques de contre-offre
- **Suivi post-candidature** : relances automatiques, détection de réponse,
  gestion des refus
- **Conseils stratégiques** : quand postuler, comment se positionner,
  quelles offres éviter

#### 3e. Système auto-apprenant

Si le système ne sait pas faire quelque chose, il l'apprend :
- **Nouveaux formulaires** : quand un site de candidature inconnu est
  rencontré, le système analyse sa structure et apprend à le remplir
- **Nouvelles plateformes** : adaptation automatique aux nouveaux job boards
- **Retour d'expérience** : apprentissage à partir des résultats
  (quels CV marchent mieux, quels types de lettres obtiennent des réponses)
- **Enrichissement continu** : base de connaissances qui grandit avec l'usage

#### Modèle de contraintes utilisateur

L'utilisateur définit un profil de prospection :
- **Géographie présentiel** : Toulouse + accessibilité transports en commun
- **Politique remote** : full-remote accepté partout dans le monde, hybride si compatible TC Toulouse
- **Préférences personnelles** : minimiser les interactions humaines, favoriser les processus asynchrones
- **Cibles salariales** : fourchette souhaitée, ajustée par localisation et type de poste
- **Compétences** : stack technique, expérience, points forts à mettre en avant
- **Blacklists** : entreprises / secteurs / types de contrat à exclure

#### Pipeline d'application automatisé

```
Offre détectée
    ↓
Matching contraintes (géo, remote, tech, salaire) → rejet ou qualification
    ↓
Score de pertinence (LLM) → priorité
    ↓
Génération CV sur mesure (adapté ATS + offre spécifique)
    ↓
Génération lettre de motivation (profil + offre + portfolio)
    ↓
Remplissage automatique formulaire / envoi (plateforme, email, API)
    ↓
Suivi automatique (confirmation, relance planifiée, détection réponse)
    ↓
Si entretien → coaching IA (simulation, recherche entreprise, techniques)
    ↓
Si offre → assistance négociation salariale
```

L'utilisateur intervient uniquement quand un entretien est décroché ou quand
une décision humaine est requise. Tout le reste est automatisé.

#### Le projet comme preuve

Ce système lui-même — son architecture, son code, son intelligence — est la
meilleure lettre de motivation possible. Il démontre :
- Maîtrise Python avancée (async, LLM, crawling, DB, API)
- Capacité de conception système complète (architecture multi-couche, tests, CI)
- Intelligence d'automatisation (LLM local, scoring, pipeline)
- Efficacité d'exécution (1700+ tests, 62 items livrés, évolution vers web)

Chaque candidature peut pointer vers ce projet comme démonstration tangible.

### 4. Applications natives multi-plateforme

Le système est accessible depuis tous les appareils, avec des applications
natives — pas une simple PWA :

- **Application Web** : interface complète pour PC/Mac, toutes fonctionnalités
- **Application Android native** : application complète sur Google Play Store,
  notifications push, expérience native
- **Application iPhone native** : application complète sur App Store,
  intégration iOS native
- **Synchronisation temps réel** : toutes les plateformes voient le même état
  instantanément (candidatures, CV générés, entretiens)

L'architecture peut évoluer d'un agent purement local vers un backend cloud
pour supporter le multi-utilisateur et la synchronisation multi-device.

## Principes de conception

### P1 — L'agent ne change pas de nature
L'agent Python reste le cerveau. Il conserve sa DB SQLite en local,
son crawler, son LLM local. L'architecture peut évoluer vers un backend
cloud pour supporter le multi-utilisateur tout en gardant ces fondamentaux.

### P1b — Inférence adaptative selon l'appareil
Tous les utilisateurs n'ont pas un appareil capable de faire tourner un LLM
en local. Le système doit s'adapter automatiquement :
- **Appareil puissant** (PC, smartphone haut de gamme) : inférence locale
  via Ollama (Gemma 4, Qwen3:8b, Nemotron) — aucun coût serveur
- **Appareil moyen** : modèle plus petit en local (Gemma 4 nano/micro),
  performances légèrement réduites mais fonctionnement autonome
- **Appareil faible** (vieux smartphone, PC modeste) : inférence déportée
  vers le backend cloud partagé — le coût est mutualisé sur le modèle
  freemium (les utilisateurs premium financent l'inférence cloud)
- **Détection automatique** : au premier lancement, le système benchmark
  l'appareil et sélectionne la stratégie optimale sans intervention

Cette approche garantit que **personne n'est exclu** par la puissance de
son matériel, tout en minimisant les coûts serveur grâce à l'inférence
locale quand c'est possible.

### P2 — L'UI est une couche de projection + contrôle
L'UI ne devient pas la source de vérité. Elle **lit** la DB et **émet des commandes**
vers l'agent via une API. Le flux de vérité reste : Agent → DB → API → UI.

### P3 — Le Sheets est conservé comme export secondaire
Google Sheets reste disponible comme vue partageable / exportable, mais n'est
plus l'interface principale de pilotage.

### P4 — Cloud quand nécessaire
L'agent démarre en local-first. L'architecture est conçue pour évoluer vers
un backend cloud (multi-utilisateur, synchronisation multi-device, disponibilité
permanente) quand le volume d'utilisateurs le justifie.

### P5 — Applications natives, pas de demi-mesure
Android natif, iPhone natif, Web complet. Pas de PWA comme compromis.
L'expérience utilisateur doit être au niveau des meilleures apps du marché.

### P6 — Itératif et borné
L'implémentation procède par phases courtes, chacune produisant un résultat
testable et visible.

### P7 — Auto-apprentissage permanent
Le système doit être capable d'apprendre de ses propres résultats et de
s'adapter automatiquement à de nouvelles situations (nouveaux formulaires,
nouvelles plateformes, nouvelles techniques de candidature).

## Stack technologique cible

| Couche | Technologie | Justification |
|--------|------------|---------------|
| Backend API | **FastAPI** | Async natif, WebSocket intégré, léger, Python |
| WebSocket | **FastAPI WebSocket** | Notifications temps réel vers l'UI |
| Frontend Web | **React + Vite** | Rapide, composants riches, écosystème immense |
| UI Components | **shadcn/ui + Tailwind** | Design moderne, accessible, responsive |
| Temps réel UI | **React Query + WebSocket** | Cache intelligent + push serveur |
| Charts | **Recharts** | Graphiques de suivi intégrés |
| Mobile natif | **React Native** | Apps Android + iPhone natives, code partagé |
| CV/PDF Engine | **WeasyPrint ou fpdf2** | Génération PDF professionnelle, templates ATS |
| Interview AI | **Ollama + prompts STAR** | Simulation entretien, coaching personnalisé |
| Form Filler | **Playwright / Crawl4AI** | Remplissage automatique formulaires web |
| Cloud backend | **À déterminer** | Multi-utilisateur, sync, disponibilité |
| DB | **SQLite** → **PostgreSQL** | Local-first puis migration cloud |
| Agent | **Python** (inchangé) | Le cerveau reste Python |
| LLM | **Ollama** (inchangé) | Gemma 4 / Qwen3:8b / Nemotron |

## Non-objectifs explicites

- Pas de remplacement de la CLI (la CLI reste fonctionnelle)
- Pas de complexité d'infrastructure prématurée (Kubernetes, microservices)
- Pas de dépendance à un LLM cloud propriétaire (le LLM local reste le défaut)
- Pas de marketplace d'emploi (on ne publie pas d'offres, on postule)

## Public cible

FastJobCrawler n'est **pas** un outil pour développeurs uniquement.

Le public cible est **toute personne qui cherche un emploi ou un meilleur emploi** :

- Le **développeur senior** en veille active qui veut optimiser sa prospection
- Le **jeune diplômé** qui ne sait pas rédiger de CV ni se vendre
- Le **travailleur en reconversion** qui ne connaît pas les codes du nouveau secteur
- Le **chômeur longue durée** qui n'a plus la motivation ou l'énergie de postuler
- Le **salarié insatisfait** qui veut tester le marché sans effort
- Le **travailleur étranger** qui doit postuler dans une langue qu'il ne maîtrise pas
- **N'importe qui, partout dans le monde**, quel que soit le niveau de compétence

Le système doit être suffisamment intelligent et guidé pour qu'un utilisateur
qui n'a jamais fait de CV puisse obtenir un résultat professionnel. L'onboarding
doit transformer un profil brut (questions/réponses guidées) en CV percutant.

## Renversement du pouvoir

L'objectif stratégique dépasse la simple recherche d'emploi.

Si chaque travailleur dispose d'un agent qui :
- postule automatiquement et massivement à sa place
- génère des CV parfaits pour chaque offre
- le prépare aux entretiens
- négocie pour lui

Alors :
- **Les entreprises doivent se battre pour attirer** — pas l'inverse
- **Les salaires montent** par compétition naturelle
- **Les conditions de travail s'améliorent** car le travailleur peut partir à tout moment
- **Le rapport de force se rééquilibre** fondamentalement

C'est le véritable objectif de FastJobCrawler : un outil qui, à l'échelle,
**change les règles du marché de l'emploi**.

## Stratégie de croissance (budget 0€)

Le projet démarre sans aucun budget marketing. La croissance doit être
organique, virale, et auto-financée.

### Viralité par le produit

- **Le résultat est la publicité** : un utilisateur qui décroche un job
  grâce au système en parle autour de lui — c'est le meilleur marketing
- **Partage intégré** : "J'ai postulé à 200 offres cette semaine avec
  FastJobCrawler" — bouton de partage direct dans l'app avec stats
- **CV avec signature** : chaque CV généré peut mentionner discrètement
  "Généré par FastJobCrawler" (désactivable en premium)
- **Programme de parrainage** : un utilisateur qui invite un ami obtient
  des candidatures gratuites supplémentaires
- **Communauté d'entraide** : forum intégré où les utilisateurs partagent
  leurs résultats, techniques, et encouragent les nouveaux

### Canaux gratuits

- **Open-source** : le code sur GitHub attire les développeurs, qui deviennent
  utilisateurs et ambassadeurs
- **Réseaux sociaux** : témoignages d'utilisateurs, captures d'écran de
  résultats, statistiques impressionnantes ("500 candidatures en 1 semaine")
- **Reddit, forums emploi** : présence dans les communautés de chercheurs d'emploi
- **Bouche-à-oreille** : le produit résout un vrai problème universel —
  tout le monde connaît quelqu'un qui cherche un emploi
- **Press/blog** : le concept ("l'IA qui rééquilibre le marché de l'emploi")
  est assez fort pour attirer l'attention médiatique naturellement

### Scalabilité à coût zéro

- **Inférence locale d'abord** : tant que l'utilisateur peut faire tourner
  le modèle sur son appareil, le coût serveur est nul
- **Backend mutualisé** : les coûts cloud ne se déclenchent que pour les
  utilisateurs sur appareils faibles — financés par le premium
- **Pas de pub, jamais** : la confiance est le capital #1, et la pub est
  le meilleur moyen de la détruire

## Monétisation

Le système doit être viable économiquement pour financer son développement
et son infrastructure, en partant de 0€.

### Modèle freemium

- **Gratuit** : profil, recherche d'offres, 20 candidatures/mois, CV basique,
  coaching entretien limité, inférence locale uniquement
- **Premium** (~5-10€/mois) : candidatures illimitées, CV sur mesure par offre,
  coaching entretien complet, relances automatiques, statistiques avancées,
  inférence cloud si appareil faible
- **Supporter** (~1€/mois) : pour ceux qui veulent juste soutenir le projet
  — même avantages que gratuit mais contribuent au financement de
  l'infrastructure pour les autres
- **Enterprise** : API pour cabinets de recrutement, intégration ATS,
  volume illimité, support dédié

### Bootstrap financier

- **Phase 1 (0 utilisateurs)** : tout en local, aucun coût d'infrastructure
- **Phase 2 (premiers utilisateurs)** : hébergement minimal (VPS ~5€/mois),
  financé par les premiers supporters
- **Phase 3 (croissance)** : les abonnements premium couvrent l'infrastructure
  cloud pour les utilisateurs sur appareils faibles
- **Phase 4 (échelle)** : l'économie d'échelle rend le coût par utilisateur
  négligeable — le modèle devient auto-suffisant

### Principes de monétisation

- Le service gratuit doit être **réellement utile** (pas un piège vers le payant)
- La valeur premium doit être **évidente et mesurable** (plus de candidatures,
  meilleurs CV, meilleur taux de réponse)
- Le tier "Supporter" à 1€/mois permet à **tout le monde** de contribuer
  sans se ruiner — 1 million de supporters = infrastructure pérenne
- Pas de dark patterns, pas de manipulation
- Le code reste open-source — la valeur est dans le service, l'infrastructure,
  et l'intelligence accumulée

## Principes directeurs de candidature

### D1 — Volume maximal, pas sélection manuelle
Le système ne présente pas un "Top 10". Il postule partout où les contraintes
sont satisfaites. L'utilisateur ne choisit pas où postuler — il définit ses
contraintes et le système couvre tout le périmètre automatiquement.

### D2 — Chaque candidature est sur mesure
Pas de lettre générique, pas de CV générique. Le LLM génère un CV + lettre
adaptés à chaque offre, mettant en avant les compétences pertinentes.

### D3 — Optimisation salariale explicite
Le scoring intègre la rémunération comme critère de priorité. À pertinence égale,
les postes mieux rémunérés passent en premier.

### D4 — Minimum d'intervention humaine
L'humain n'intervient que quand c'est strictement nécessaire : validation
d'un entretien, réponse à une question non automatisable. Tout le reste —
découverte, candidature, relance — est automatisé.

### D5 — Le code est le CV
Ce projet est la pièce maîtresse de chaque candidature technique. Son existence,
sa qualité, son ambition sont la preuve de compétence du candidat développeur.

### D6 — Accessible à tous
Le système doit pouvoir être utilisé par quelqu'un qui ne sait pas rédiger
un CV, ne connaît pas les techniques d'entretien, ne parle pas la langue
du pays ciblé. L'intelligence du système compense les lacunes de l'utilisateur.

### D7 — Apprentissage continu
Le système s'améliore automatiquement : quels CV obtiennent des réponses,
quels types de lettres fonctionnent, quels formulaires nécessitent quelle
approche. Chaque candidature enrichit la base de connaissances.
