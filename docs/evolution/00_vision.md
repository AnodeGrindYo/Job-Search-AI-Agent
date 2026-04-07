# 00 — Vision produit

## Constat de départ

FastJobCrawler est aujourd'hui un moteur de prospection emploi local-first
fonctionnel mais exclusivement piloté en CLI. Il **découvre** et **analyse** mais
ne **candidature pas**. Le suivi se fait via Google Sheets. Trois problèmes
fondamentaux :

1. **Passif** — Le système trouve des offres mais ne postule pas. L'utilisateur doit tout faire à la main.
2. **Opaque** — On ne voit pas ce que l'agent fait en temps réel
3. **Non scalable** — Impossible de couvrir toutes les offres pertinentes dans le monde
4. **Non mobile** — Impossible de suivre depuis un smartphone

## Vision cible

Transformer FastJobCrawler en **une machine d'application emploi autonome** —
un système qui ne se contente pas de surveiller le marché mais qui **postule
activement, massivement et intelligemment** partout où l'utilisateur peut
travailler, avec la meilleure candidature possible pour chaque poste, en
visant systématiquement la meilleure rémunération atteignable.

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

### 3. Machine d'application massive

Le système ne « recommande » pas — il **agit**. L'ambition n'est pas un "Top 10"
consultatif mais une automatisation agressive qui :

- **Postule partout** où les contraintes utilisateur sont respectées, dans le monde entier
- **Adapte chaque candidature** au poste (lettre sur mesure, mise en valeur des compétences pertinentes)
- **Optimise la rémunération** : cible les offres les mieux payées en priorité
- **Minimise les contacts interpersonnels** : automatise tout ce qui peut l'être (découverte, candidature, relance), ne sollicite l'humain que pour les entretiens inévitables
- **Utilise le projet lui-même** comme preuve de compétence — ce système est le portfolio vivant du candidat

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
Génération candidature sur mesure (lettre + mise en valeur adaptée)
    ↓
Envoi automatisé (formulaire web, email, API plateforme)
    ↓
Suivi automatique (confirmation, relance planifiée, détection réponse)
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

### 4. Multi-device

Accessible depuis :
- Le **PC** (interface web locale complète)
- Le **smartphone Android** (même interface web, responsive, via tunnel ou réseau local)
- L'agent reste **100% local** — pas de cloud, pas de SaaS

## Principes de conception

### P1 — L'agent ne change pas de nature
L'agent Python reste le cerveau. Il tourne en local. Il garde sa DB SQLite,
son crawler, son LLM local. Rien de tout ça ne migre vers le cloud.

### P2 — L'UI est une couche de projection + contrôle
L'UI ne devient pas la source de vérité. Elle **lit** la DB et **émet des commandes**
vers l'agent via une API. Le flux de vérité reste : Agent → DB → API → UI.

### P3 — Le Sheets est conservé comme export secondaire
Google Sheets reste disponible comme vue partageable / exportable, mais n'est
plus l'interface principale de pilotage.

### P4 — Pas de cloud obligatoire
Tout fonctionne en local. Le multi-device se fait par tunnel (ex: Tailscale,
ngrok, ou simple réseau local WiFi).

### P5 — Architecture simple, pas d'usine à gaz
FastAPI + WebSocket + UI web légère. Pas de Kubernetes, pas de microservices,
pas de message broker. Un processus Python, un serveur web, une DB.

### P6 — Itératif et borné
L'implémentation procède par phases courtes, chacune produisant un résultat
testable et visible.

## Stack technologique cible

| Couche | Technologie | Justification |
|--------|------------|---------------|
| Backend API | **FastAPI** | Async natif, WebSocket intégré, léger, Python |
| WebSocket | **FastAPI WebSocket** | Notifications temps réel vers l'UI |
| Frontend | **React + Vite** | Rapide, composants riches, écosystème immense |
| UI Components | **shadcn/ui + Tailwind** | Design moderne, accessible, responsive |
| Temps réel UI | **React Query + WebSocket** | Cache intelligent + push serveur |
| Charts | **Recharts** | Graphiques de suivi intégrés |
| Mobile | **PWA (Progressive Web App)** | Installable sur Android, pas d'app native nécessaire |
| Tunnel multi-device | **Tailscale / réseau local** | Accès depuis le téléphone sans cloud |
| DB | **SQLite** (inchangé) | Source de vérité, pas de migration |
| Agent | **Python** (inchangé) | Le cerveau reste en local |
| LLM | **Ollama** (inchangé) | Qwen3:8b / Nemotron |

## Non-objectifs explicites

- Pas de création de compte / authentification (c'est un outil personnel)
- Pas de déploiement cloud
- Pas d'app native Android (la PWA suffit)
- Pas de remplacement de la CLI (la CLI reste fonctionnelle)
- Pas de migration de la DB vers PostgreSQL ou autre

## Principes directeurs de candidature

### D1 — Volume maximal, pas sélection manuelle
Le système ne présente pas un "Top 10". Il postule partout où les contraintes
sont satisfaites. L'utilisateur ne choisit pas où postuler — il définit ses
contraintes et le système couvre tout le périmètre automatiquement.

### D2 — Chaque candidature est sur mesure
Pas de lettre générique. Le LLM génère une candidature adaptée à chaque offre,
mettant en avant les compétences pertinentes et le projet lui-même comme preuve.

### D3 — Optimisation salariale explicite
Le scoring intègre la rémunération comme critère de priorité. À pertinence égale,
les postes mieux rémunérés passent en premier.

### D4 — Minimum d'intervention humaine
L'humain n'intervient que quand c'est strictement nécessaire : validation
d'un entretien, réponse à une question non automatisable. Tout le reste —
découverte, candidature, relance — est automatisé.

### D5 — Le code est le CV
Ce projet est la pièce maîtresse de chaque candidature. Son existence, sa qualité,
son ambition sont la meilleure preuve de compétence du candidat.
