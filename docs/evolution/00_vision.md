# 00 — Vision produit

## Constat de départ

FastJobCrawler est aujourd'hui un moteur de prospection emploi local-first
fonctionnel mais exclusivement piloté en CLI. Le suivi se fait via Google Sheets,
ce qui pose trois problèmes fondamentaux :

1. **Opaque** — On ne voit pas ce que l'agent fait en temps réel
2. **Passif** — On ne peut pas intervenir pendant l'exécution
3. **Limité** — Le Sheets ne reflète pas la richesse des données internes
4. **Non mobile** — Impossible de suivre depuis un smartphone

## Vision cible

Transformer FastJobCrawler en **le système de prospection emploi automatisée
le plus puissant et le plus ergonomique possible**, avec :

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

### 3. Intelligence de pilotage

Le système fournit des **recommandations actionnables** :
- Top 10 des candidatures prioritaires aujourd'hui
- Entreprises les plus prometteuses non encore contactées
- Offres qui vont expirer bientôt
- Sources qui n'ont pas été crawlées depuis longtemps
- Statistiques de progression (taux de réponse, couverture géographique, etc.)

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
