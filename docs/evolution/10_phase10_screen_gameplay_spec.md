# 10 - Phase 10 screen and gameplay specification

## Goal

Translate the product fantasy into screen-by-screen runtime behavior that Codex can implement incrementally.

## Core loops

### Session loop
1. Open the QG
2. Read machine state and live campaign events
3. Inspect new opportunities or alerts
4. Adjust campaigns / forge / doctrines / profile when needed
5. Prepare for interview boss fights when triggered
6. Leave the machine running

### Macro progression loop
1. Improve profile and doctrine
2. Expand coverage on the world map
3. Qualify better quests / companies
4. Improve document builds
5. Launch stronger campaigns
6. Receive better signals / interviews / offers
7. Prepare and win interviews

## Screen inventory

### 1. QG
Purpose:
- primary command room
- central emotional and operational hub

Must contain:
- global machine status
- campaigns-in-progress summary
- live journal strip
- elite opportunities panel
- boss-fight / interview reminder panel
- quick access to other screens
- visible room life and characters

Visible state changes a human must perceive:
- new event appears clearly as new
- campaign status changes are readable without drilling down
- urgent items stand out from background noise

### 2. Carte / scanner
Purpose:
- express coverage, exploration, region-level opportunity density, scan activity

Must contain:
- global map center
- region overlays
- scan state
- active routes / hubs
- regional detail panel
- coverage and density widgets

Visible state changes:
- region selected state is obvious
- scan active state is obvious
- route/hub activity is obvious

### 3. Quetes / opportunities
Purpose:
- turn opportunities into readable mission cards rather than ugly listings

Must contain:
- list/grid of opportunity cards
- fit/difficulty/reward/friction indicators
- filters
- selected-card details
- rarity and priority states

Visible state changes:
- selected opportunity is unmistakable
- urgent / rare / elite items differ visually
- filters modify the visible list predictably

### 4. Forge
Purpose:
- represent document build preparation as a loadout/equipment workshop

Must contain:
- current CV build variants
- letter / email / evidence panels
- ATS visibility zone
- compile / queue / recommendation surfaces
- forge room context

Visible state changes:
- active build is obvious
- ATS score or quality changes are visually legible
- queued build / compiling state is visibly distinct

### 5. Campagnes
Purpose:
- express orchestration rather than repetitive application clicks

Must contain:
- campaign cards
- wave launch CTA
- scope / target / intensity / personalization indicators
- resource and source activation indicators
- state pipeline

Visible state changes:
- active vs planned vs blocked campaign states are obvious
- launching a wave creates visible change
- changed resource allocation is visible

### 6. Journal
Purpose:
- convert machine activity into a satisfying live campaign narrative

Must contain:
- chronological event feed
- severity markers
- summary panels
- interview / signal / message highlights

Visible state changes:
- new events visibly arrive
- read vs unread is distinguishable
- critical vs routine is distinguishable

### 7. Arene
Purpose:
- frame interviews as boss fights and rehearsal spaces

Must contain:
- interviewer / recruiter presence
- prompt/question zone
- answer selection or drill zone
- prep score / weaknesses / suggested drills
- timer / pressure handling

Visible state changes:
- chosen answer state is obvious
- good vs bad feedback produces visibly different feedback
- timer pressure escalates visibly

### 8. Laboratoire
Purpose:
- expose doctrines, thresholds, autonomy, aggressiveness, safety bounds

Must contain:
- doctrine graph or node layout
- autonomy settings
- presets
- thresholds and rules
- dependency visibility

Visible state changes:
- active doctrine path is obvious
- locked vs unlocked vs selected is obvious
- changed autonomy setting is visible without reading raw JSON-like values

### 9. Profil / candidate build
Purpose:
- frame the user's target profile like a character build

Must contain:
- class / specializations
- languages
- geography and salary targets
- stack badges
- autonomy preferences
- strong/secondary skills

Visible state changes:
- selected class/spec changes are obvious
- changed constraints visibly update the sheet

### 10. Base des agents
Purpose:
- show the machine as staffed and operating through rooms

Must contain:
- room overview
- assigned agents
- room-level KPIs
- role/state indicators

Visible state changes:
- active rooms pulse or otherwise signal activity
- staffing changes are visible
- alerts are localized to rooms

### 11. Messagerie recruteurs
Purpose:
- show recruiter communication as part of the campaign loop

Must contain:
- conversation list
- current thread
- quick actions
- tags
- calendar hints

Visible state changes:
- new message state is obvious
- urgent or positive signals are visually distinct

### 12. Dossier entreprise
Purpose:
- frame company research as high-value targeting intelligence

Must contain:
- identity panel
- culture/stack panel
- salary/advantages
- contacts
- estimated chances / fit widgets
- launch candidacy CTA

Visible state changes:
- company selected state is obvious
- chance / fit changes are visually meaningful

## Navigation graph

Primary navigation:
- QG -> Carte / Quetes / Forge / Campagnes / Journal / Arene / Laboratoire / Profil / Base des agents

Secondary drill-downs:
- QG -> specific opportunity
- QG -> urgent interview
- Carte -> region details
- Quetes -> company dossier
- Campagnes -> campaign details
- Journal -> event origin screen
- Arene -> drill selection
- Profil -> onboarding or build refinement

## Human-visible validation rule

Every screen item must later define:
- what a human should be able to understand in under 3 seconds,
- what changes must remain visible after resize,
- what interactive state changes must be visually testable.
