# FASTJOBCRAWLER — GAME DESIGN + UX DESIGN SPEC
## Jeu vidéo de conquête d’emploi branché sur le moteur réel d’automatisation

Version : v1  
Langue : français  
Format : spécification produit / UX / game design  
Base étudiée : repository FastJobCrawler, trackers EVO/INIT, README, AGENTS, captures du Control Room

---

## 1. Résumé exécutif

FastJobCrawler ne doit pas être présenté comme un simple tableau de bord de recherche d’emploi avec une couche de gamification décorative.

Le bon produit est un **vrai jeu de stratégie/RPG de commandement**, dont les mécaniques, les boucles de progression et les écrans reposent sur les vraies capacités du moteur :

- découverte mondiale de sources ;
- crawling et extraction d’offres ;
- qualification des entreprises et des opportunités ;
- génération automatique de dossiers optimisés ;
- adaptation à des plateformes variées ;
- envoi automatique à grande échelle ;
- relances ;
- suivi opérationnel ;
- préparation aux entretiens ;
- apprentissage continu.

Le joueur ne “cherche pas du travail” au sens classique.  
Il **pilote une machine autonome de conquête d’opportunités**, capable de couvrir massivement le marché mondial, pendant qu’il conserve un rôle de stratège, d’arbitre et de combattant pour les moments décisifs.

L’ambition UX n’est donc pas seulement d’être ergonomique.  
Elle est de transformer une activité psychologiquement épuisante en un système :

- motivant ;
- lisible ;
- satisfaisant ;
- émotionnellement soutenable ;
- réellement plus efficace qu’une recherche d’emploi classique.

---

## 2. Vision produit

### 2.1 Vision centrale

Créer un jeu vidéo qui utilise réellement FastJobCrawler pour :

- cartographier le marché de l’emploi mondial ;
- trouver toutes les opportunités possibles pour un profil donné ;
- lancer des campagnes massives de candidature optimisée ;
- automatiser le suivi ;
- entraîner l’utilisateur aux entretiens ;
- maximiser la probabilité d’obtenir un emploi.

### 2.2 Formulation de la promesse

Le ressenti cible n’est pas :

> “je vais encore subir une recherche d’emploi”.

Le ressenti cible est :

> “j’ai un quartier général, des agents, des campagnes, des builds documentaires, une carte du monde, et une machine qui travaille pour moi en permanence pour conquérir toutes les opportunités possibles”.

### 2.3 Positionnement

Le produit se situe à la croisée de :

- **RPG stratégique** ;
- **jeu de gestion** ;
- **jeu de commandement tactique** ;
- **simulation d’opérations** ;
- **outil réel d’automatisation de recherche d’emploi**.

Ce n’est ni un MMO, ni un idle game stupide, ni un fake jeu éducatif.  
C’est un **vrai produit utile**, dont l’interface principale prend la forme d’un jeu.

---

## 3. Ce que le produit doit absolument refléter

Le document UX précédent passait encore trop vite sur la promesse centrale.  
Ici, elle devient le socle absolu :

- si 1000 candidatures pertinentes sont réellement possibles dans le monde pour un profil donné, le système doit tendre vers la capacité de les faire ;
- l’utilisateur ne doit rater aucune opportunité détectable par le système ;
- chaque candidature doit être optimisée autant que possible ;
- le système doit réduire au maximum l’effort humain répétitif ;
- l’utilisateur n’intervient plus comme exécutant, mais comme pilote et combattant sur les moments critiques.

En termes de design, cela implique :

1. le jeu ne doit jamais ralentir le moteur ;
2. l’automatisation est le cœur du produit ;
3. le jeu donne une forme, une lisibilité, une dynamique émotionnelle et un plaisir d’usage à cette automatisation ;
4. le “fun” n’est pas cosmétique, il est structurel.

---

## 4. Direction visuelle

## 4.1 Référence de style pertinente

La direction visuelle doit aller vers un **pixel art 2D vue du dessus / trois quarts**, proche d’un jeu de gestion narratif ou d’un petit RPG de bureau/guilde.

Le style montré dans l’image partagée est une très bonne direction pour plusieurs raisons :

- lisible ;
- chaleureux ;
- ludique sans être infantile ;
- réalisable sans budget AAA ;
- compatible avec des agents IA de génération de code ;
- facile à décliner en UI desktop et mobile ;
- cohérent avec un sentiment de “base”, “bureau”, “agence”, “guilde”, “QG”.

## 4.2 Niveau d’ambition graphique réaliste

Le bon niveau n’est pas :

- 3D réaliste ;
- combat temps réel complexe ;
- animations lourdes ;
- assets hyper détaillés.

Le bon niveau est :

- décors modulaires en pixel art ;
- personnages simples mais expressifs ;
- pièces thématiques ;
- cartes stylisées ;
- UI superposée propre ;
- petites animations lisibles ;
- effets sonores simples ;
- feedbacks satisfaisants.

## 4.3 Principes esthétiques

- ambiance bureau/guilde/cellule d’opérations ;
- pixel art propre, contrasté, lisible ;
- palette sombre + touches lumineuses ;
- accent sur la lisibilité plutôt que sur la surdécoration ;
- monde professionnel stylisé, pas fantasy médiévale caricaturale ;
- peu d’éléments gratuits.

---

## 5. Fantasy produit

Le joueur n’incarne pas un demandeur d’emploi humilié par des plateformes.  
Il incarne le **chef d’une cellule d’opérations de conquête d’emploi**.

Univers implicite :

- une guilde moderne ;
- un réseau d’agents ;
- un quartier général ;
- des zones du monde à explorer ;
- des cibles à qualifier ;
- des campagnes à lancer ;
- des dossiers à forger ;
- des entretiens à remporter.

L’univers doit rester stylisé mais crédible.  
Le ton n’est ni ridicule, ni heroic fantasy lourde.  
C’est un **RPG stratégique contemporain**, centré sur la progression, la maîtrise et la campagne.

---

## 6. Traduction ludique des vraies fonctions FastJobCrawler

Chaque capacité réelle du moteur doit recevoir une traduction jeu claire.

| Fonction réelle | Traduction jeu |
|---|---|
| Découverte de sources | Exploration / reconnaissance / éclaireurs |
| Crawling multi-plateformes | Déploiement d’agents sur le terrain |
| Qualification d’opportunités | Analyse de quêtes / estimation de difficulté |
| Qualification d’entreprises | Renseignement / fiches de faction |
| Génération de CV et lettres | Forge / atelier documentaire |
| Adaptation à formulaires | Kit d’infiltration / protocoles de plateforme |
| Envoi automatique | Lancement de missions / campagnes |
| Relance | Réengagement / pression diplomatique |
| Suivi des réponses | Journal de guerre / courriers entrants / signaux |
| Préparation entretien | Arène / simulation / sparring |
| Apprentissage système | Doctrine / amélioration tactique / nouvelles techniques |

---

## 7. Principes de design incontournables

## 7.1 Le jeu ne doit jamais bloquer l’efficacité

Le système réel continue de fonctionner même si l’utilisateur ne joue pas.

## 7.2 Le jeu remplace la corvée par de la stratégie

Le joueur ne doit pas cliquer 400 fois sur “postuler”.  
Il doit régler des doctrines, lancer des campagnes, arbitrer des priorités, valider les points sensibles.

## 7.3 Le produit doit rester accessible à n’importe qui

Malgré le feeling RPG, l’interface doit être compréhensible par quelqu’un qui n’aime pas les jeux vidéo.

## 7.4 La progression doit correspondre à une montée en puissance réelle

Pas de faux XP sans signification.  
Toute progression doit refléter :

- meilleure couverture ;
- meilleure pertinence ;
- meilleure vitesse ;
- meilleure qualité documentaire ;
- meilleure préparation aux entretiens ;
- meilleure capacité d’automatisation.

## 7.5 Le système doit protéger psychologiquement l’utilisateur

La recherche d’emploi épuise.  
Le jeu doit :

- absorber une partie de la charge émotionnelle ;
- valoriser la progression réelle ;
- contextualiser les refus ;
- éviter toute punition humiliante.

---

## 8. Public cible

## 8.1 Cible primaire

Personnes qui veulent maximiser radicalement leur recherche d’emploi, y compris à grande échelle, sans subir les tâches répétitives.

## 8.2 Cibles secondaires

- profils techniques familiers des dashboards et de l’automatisation ;
- profils non techniques attirés par une interface claire et motivante ;
- personnes fatiguées ou démoralisées par les plateformes d’emploi classiques ;
- personnes voulant industrialiser candidatures spontanées, job boards, et suivi.

---

## 9. Boucle de gameplay principale

La boucle centrale du jeu doit être extrêmement claire.

### Boucle macro

1. définir ou ajuster la doctrine du profil ;
2. explorer de nouveaux territoires et de nouvelles sources ;
3. révéler des opportunités ;
4. forger les meilleurs dossiers ;
5. lancer des campagnes automatiques ;
6. recevoir des retours, signaux, réponses et entretiens ;
7. se préparer et remporter les entretiens ;
8. améliorer la machine ;
9. recommencer à plus grande échelle.

### Boucle quotidienne

1. ouvrir le QG ;
2. lire le journal de campagne ;
3. inspecter les nouvelles découvertes ;
4. arbitrer les opportunités de haut niveau ;
5. lancer ou ajuster des campagnes ;
6. traiter les réponses importantes ;
7. faire éventuellement une session d’entraînement d’entretien ;
8. repartir pendant que la machine continue seule.

### Boucle émotionnelle

- curiosité : “qu’est-ce que le système a découvert ?”
- satisfaction : “la carte s’ouvre, les opportunités montent”
- contrôle : “j’oriente la stratégie”
- récompense : “des candidatures partent, des retours arrivent”
- tension : “entretien à préparer”
- maîtrise : “je deviens meilleur, et la machine aussi”

---

## 10. Core gameplay systems

## 10.1 Création du build candidat

Le “personnage” est la projection du profil réel.

### Composants du build
- classe principale ;
- spécialisations ;
- compétences fortes ;
- compétences secondaires ;
- langue(s) ;
- contraintes géographiques ;
- salaire cible ;
- secteurs visés ;
- niveau d’autonomie accepté ;
- style de campagne.

### Exemples de classes
- AI Engineer
- Data Scientist
- ML Engineer
- Backend Engineer
- Full Stack Engineer
- DevOps / Platform Engineer
- Research Engineer

### Exemples de spécialisations
- NLP
- Computer Vision
- Agents / Tool Use
- Data Platform
- MLOps
- LLM Engineering
- Backend Python
- Distributed Systems

Le système doit visuellement rendre le build séduisant, comme un écran de fiche de personnage.

---

## 10.2 Carte du monde / exploration

Le marché de l’emploi doit devenir une carte.

### Ce que représente la carte
- régions ;
- pays ;
- zones linguistiques ;
- grandes familles de plateformes ;
- secteurs ;
- densité d’opportunités ;
- couverture actuelle ;
- rendement ;
- potentiel inexploité.

### Fonctions ludiques
- déployer des éclaireurs ;
- ouvrir une nouvelle zone ;
- voir la saturation ou la rareté ;
- lancer des campagnes ciblées par territoire ;
- comparer rendement local / international / remote.

### Fonctions métier derrière
- sources actives ;
- volume d’offres ;
- pertinence moyenne ;
- possibilité de candidature spontanée ;
- taux de retour ;
- contraintes culturelles et linguistiques.

---

## 10.3 Système de quêtes

Les opportunités sont représentées comme des quêtes.

### Types de quêtes
- offre standard ;
- offre premium ;
- opportunité rare ;
- candidature spontanée à fort potentiel ;
- campagne de saturation ;
- reconquête d’entreprise déjà approchée ;
- mission d’élite ;
- entretien confirmé.

### Informations affichées
- récompense attendue ;
- difficulté ;
- adéquation au build ;
- intérêt stratégique ;
- vitesse de traitement ;
- friction de candidature ;
- rareté ;
- source ;
- fiabilité.

### Objectif UX
Permettre une lecture rapide et satisfaisante du marché sans reproduire l’horreur des listes classiques de job boards.

---

## 10.4 Forge documentaire

La forge est un des systèmes les plus importants.

Elle transforme les fonctions réelles suivantes :
- CV profile ;
- génération CV par offre ;
- rendu PDF ;
- lettres ;
- adaptation selon plateforme et cible.

### Sous-zones de la forge
- forge de CV ;
- atelier lettres ;
- atelier mails ;
- bibliothèque de variantes ;
- galerie des builds documentaires ;
- amélioration continue.

### Ressenti cible
Préparer un équipement avant une campagne.

### UX attendue
Le joueur voit :
- quels templates performent ;
- quelles compétences sont mises en avant ;
- quels mots-clés ATS manquent ;
- quelles versions linguistiques existent ;
- quels builds sont recommandés selon la campagne.

---

## 10.5 Campagnes automatiques

C’est le cœur industriel du jeu.

Le joueur ne lance pas des actions unitaires.  
Il lance des campagnes.

### Une campagne contient
- objectif ;
- zone ;
- type de cibles ;
- intensité ;
- budget de temps machine ;
- niveau de personnalisation ;
- vitesse d’envoi ;
- stratégie de relance ;
- critères d’arrêt ;
- critères d’escalade vers l’utilisateur.

### Exemples de campagnes
- Offensive IA France + remote Europe
- Percée startups agents IA
- Saturation grands comptes data/IA
- Candidatures spontanées Toulouse tech
- Expansion full remote anglophone
- Reconquête suite à refus silencieux

### UX attendue
Créer une vraie sensation de commandement.

---

## 10.6 Système de suivi

Le suivi ne doit pas être une feuille triste.  
Il doit être un **journal de campagne**.

### États métier à représenter
- repéré ;
- qualifié ;
- prêt ;
- envoyé ;
- en attente ;
- relancé ;
- réponse positive ;
- refus ;
- entretien ;
- offre ;
- archivé.

### Représentation ludique
- chronologie ;
- rapport journalier ;
- notifications stylisées ;
- messagerie de campagne ;
- fil des événements importants.

### Important
Le vocabulaire doit rester clair.  
Le jeu peut styliser la forme, mais pas sacrifier la compréhension.

---

## 10.7 Boss fights : entretiens

L’entretien est le vrai boss fight.

Le système d’entretien doit être l’un des moments les plus forts du produit.

### Types de boss
- screening RH ;
- premier entretien recruteur ;
- entretien manager ;
- entretien technique ;
- exercice maison ;
- panel ;
- offre / négociation finale.

### Ce que propose le jeu
- simulation ciblée ;
- persona d’intervieweur ;
- arène de préparation ;
- questions attendues ;
- angles de réponse ;
- points faibles ;
- preuve mobilisable ;
- révision rapide juste avant entretien.

### Sens ludique
Là, le joueur redevient acteur principal.  
La machine prépare le terrain, mais le boss se gagne par la préparation et la maîtrise.

---

## 11. Ressources du jeu

Il ne faut pas de monnaie absurde.  
Les ressources doivent être à la fois ludiques et fondées sur le réel.

## 11.1 Couverture
Jusqu’où la machine voit le marché.

## 11.2 Pression
Intensité opérationnelle des campagnes.

## 11.3 Précision
Qualité du matching et de la personnalisation.

## 11.4 Rendement
Capacité à convertir le volume en candidatures réellement utiles.

## 11.5 Élan
Dynamique positive : réponses, entretiens, progrès, signaux favorables.

## 11.6 Préparation
Niveau de readiness pour les boss fights.

## 11.7 Preuve
Qualité des éléments concrets mobilisables pour convaincre.

## 11.8 Endurance
Charge mentale et capacité de l’utilisateur à tenir dans la durée.

L’endurance est essentielle : l’UX doit éviter l’épuisement, même si le moteur tourne fort.

---

## 12. Progression

## 12.1 Progression du joueur
- meilleure compréhension du marché ;
- meilleure stratégie ;
- meilleure capacité de priorisation ;
- meilleure préparation aux entretiens ;
- meilleure lecture des signaux.

## 12.2 Progression de la machine
- plus de sources ;
- meilleurs classements ;
- meilleurs documents ;
- meilleure adaptation ;
- meilleure détection des opportunités intéressantes ;
- meilleure couverture mondiale.

## 12.3 Meta-progression
- doctrines débloquées ;
- presets de campagne ;
- templates haut rendement ;
- bibliothèques de réponses d’entretien ;
- spécialisations complémentaires ;
- modes d’autonomie plus avancés.

---

## 13. Parcours utilisateur optimal

## 13.1 Onboarding

L’onboarding doit être un vrai tutoriel de mise en base.

### Objectifs
- faire comprendre la promesse ;
- construire le build ;
- récupérer les informations nécessaires ;
- définir la doctrine ;
- choisir le degré d’autonomie ;
- montrer rapidement des résultats.

### Parcours recommandé
1. bienvenue au QG ;
2. création du build candidat ;
3. import ou construction du profil ;
4. choix des zones et priorités ;
5. choix du style de campagne ;
6. calibration de l’autonomie ;
7. première exploration ;
8. premières quêtes révélées ;
9. première forge ;
10. première campagne prête.

### Règle
Le premier vrai bénéfice doit arriver vite.

---

## 13.2 Première session

À la fin de la première session, l’utilisateur doit avoir :
- un build candidat ;
- une base doctrinale ;
- une carte partiellement révélée ;
- quelques opportunités ;
- un premier set documentaire ;
- au moins une campagne prête à être lancée.

---

## 13.3 Vie normale du produit

Ensuite, le produit entre dans un rythme stable :

- le moteur découvre ;
- le joueur vient piloter ;
- les candidatures partent ;
- les réponses remontent ;
- les boss fights approchent ;
- le système s’améliore.

---

## 14. Architecture des écrans

## 14.1 QG / écran principal

### Rôle
Hub principal.

### Contenu
- état global ;
- campagnes en cours ;
- journal vivant ;
- alertes ;
- opportunités d’élite ;
- boss fights proches ;
- accès rapides.

### Sens ludique
C’est la salle de commandement.

---

## 14.2 Carte du monde

### Rôle
Vue exploration et couverture.

### Contenu
- régions ;
- densité ;
- zones chaudes ;
- zones peu exploitées ;
- sources majeures ;
- rendement ;
- campagnes par zone.

### Sens ludique
Explorer, étendre, arbitrer.

---

## 14.3 Tableau des quêtes

### Rôle
Vue opportunités.

### Contenu
- offres ;
- candidatures spontanées ;
- entreprises à fort potentiel ;
- missions rares ;
- signaux montants.

### Comportement UX
Filtres simples, vues compactes, hiérarchie claire.

---

## 14.4 Forge

### Rôle
Production des assets de campagne.

### Contenu
- CV ;
- lettres ;
- mails ;
- pitchs ;
- preuves ;
- templates ;
- performances comparées.

---

## 14.5 Table de guerre

### Rôle
Gestion des campagnes.

### Contenu
- campagnes actives ;
- campagnes planifiées ;
- intensité ;
- couverture ;
- file d’envoi ;
- relances ;
- critères.

---

## 14.6 Journal de campagne

### Rôle
Rendre visible et satisfaisant ce que le système accomplit.

### Contenu
- découvertes ;
- envois ;
- réponses ;
- changements d’état ;
- nouvelles sources ;
- opportunités rares ;
- alertes critiques.

---

## 14.7 Arène d’entretien

### Rôle
Préparation ciblée.

### Contenu
- sessions à venir ;
- simulation ;
- feedback ;
- dossiers de preuve ;
- fiches entreprise ;
- questions probables.

---

## 14.8 Laboratoire / doctrines

### Rôle
Réglages avancés.

### Contenu
- règles d’autonomie ;
- seuils ;
- niveaux d’agressivité ;
- modes de personnalisation ;
- contraintes légales et réputationnelles ;
- templates de campagne.

---

## 15. Système de modes de jeu

Le produit doit proposer plusieurs modes clairs.

## 15.1 Mode Observateur
Le système agit, l’utilisateur regarde et comprend.

## 15.2 Mode Stratège
L’utilisateur ajuste les campagnes et les doctrines.

## 15.3 Mode Artisan
L’utilisateur s’implique dans la forge documentaire.

## 15.4 Mode Combat
L’utilisateur se concentre sur les entretiens.

## 15.5 Mode Full Autopilot
La machine fait presque tout ce qui est possible, avec notifications seulement sur les cas sensibles.

---

## 16. HUD et UI

## 16.1 HUD principal

Toujours accessible :
- état de la machine ;
- campagnes en cours ;
- nouveaux événements ;
- entretiens proches ;
- couverture ;
- rendement ;
- raccourcis.

## 16.2 Principes UI
- très lisible ;
- peu de jargon backend ;
- icônes simples ;
- micro-animations courtes ;
- densité maîtrisée ;
- navigation immédiate.

## 16.3 Principes ergonomiques
- pas de redondance massive ;
- pas de texte de dev exposé ;
- pas de 500 bruts en face utilisateur ;
- états vides utiles ;
- erreurs actionnables ;
- cartes compactes ;
- filtres compréhensibles ;
- hiérarchie visuelle forte.

---

## 17. Direction UX par rapport au Control Room actuel

Le Control Room actuel montre un socle utile, mais il souffre encore de plusieurs problèmes :

- trop de jargon interne ;
- trop de redondance ;
- trop de vides ;
- erreurs brutes visibles ;
- hiérarchie visuelle insuffisante ;
- absence de parcours joueur clair ;
- promesse industrielle insuffisamment incarnée.

La future version jeu doit donc :

1. transformer les pages en lieux ;
2. transformer les métriques en ressources lisibles ;
3. transformer les listes en quêtes et campagnes ;
4. transformer les flux techniques en journal vivant ;
5. rendre l’automatisation centrale et désirable ;
6. rendre chaque écran utile même pour un non-tech.

---

## 18. Microcopy

Le ton doit être :
- énergique ;
- clair ;
- non infantilisant ;
- non corporate fade ;
- non technoïde incompréhensible.

### Exemples de bon ton
- “Nouvelle route repérée”
- “Campagne prête au lancement”
- “Opportunité rare détectée”
- “Forge optimisée”
- “Entretien dans 18 heures”
- “Signal positif reçu”
- “Doctrine mise à jour”
- “Couverture mondiale étendue”

### Exemples à éviter
- “bounded backend contract”
- “live socket visible”
- “API request failed: 500”
- “LLM-qualified candidate”
- “source mutation APIs only”

---

## 19. Conception émotionnelle

Le produit doit soutenir le joueur émotionnellement.

### Ce qu’il doit produire
- sentiment de progression ;
- maîtrise ;
- curiosité ;
- tension saine ;
- fierté ;
- soulagement.

### Ce qu’il doit éviter
- honte ;
- surcharge ;
- confusion ;
- impression d’échec systémique ;
- gamification humiliante du rejet.

Les refus doivent être traités comme des données de campagne, pas comme des défaites morales.

---

## 20. Desktop et mobile

## 20.1 Desktop
Support principal pour :
- carte du monde ;
- forge ;
- campagnes ;
- journal complet ;
- analyse.

## 20.2 Mobile
Support compagnon pour :
- consulter les événements ;
- arbitrer rapidement ;
- valider certaines décisions ;
- préparer un entretien ;
- relire des réponses ;
- recevoir des alertes.

Le mobile n’a pas besoin d’exposer tout l’arsenal au même niveau.

---

## 21. Structure produit recommandée

### Acte 1 — Installation de la cellule
- build candidat ;
- premier territoire ;
- première forge ;
- première mission.

### Acte 2 — Industrialisation
- multiplication des sources ;
- campagnes massives ;
- couverture mondiale ;
- adaptation multi-plateformes.

### Acte 3 — Domination tactique
- machine très autonome ;
- quêtes d’élite ;
- plus d’entretiens ;
- meilleure préparation.

### Acte 4 — Conversion
- gestion des offres ;
- négociation ;
- victoire finale.

---

## 22. MVP réaliste

Le MVP jeu ne doit pas essayer d’être un RPG géant complet.

Il doit déjà donner la sensation juste.

### MVP recommandé
- QG pixel art simple ;
- carte stylisée de couverture ;
- tableau de quêtes ;
- forge documentaire ;
- table de guerre ;
- arène d’entretien simple ;
- journal vivant ;
- quelques animations légères ;
- vraie connexion au backend existant.

### Ce que le MVP doit déjà accomplir
- rendre la promesse claire ;
- rendre l’automatisation désirable ;
- rendre l’usage plaisant ;
- rendre la progression visible.

---

## 23. Ce qu’il faut absolument éviter

- faux skin RPG sur une UI triste ;
- jargon de dev partout ;
- animations inutiles ;
- surcharge de fenêtres ;
- progression mensongère ;
- système trop compliqué pour un non-joueur ;
- friction ajoutée au lieu d’être retirée ;
- monde “fantasy” ridicule déconnecté du produit ;
- clics répétitifs là où l’automatisation doit agir.

---

## 24. Roadmap UX / Game design

## Phase A — Refonte conceptuelle
- fixer le fantasy framing ;
- renommer les pages en lieux et systèmes ;
- définir la hiérarchie du HUD ;
- nettoyer la terminologie.

## Phase B — Prototype jouable desktop
- QG ;
- quêtes ;
- campagne ;
- forge ;
- journal.

## Phase C — Carte du monde
- couverture ;
- exploration ;
- régions ;
- chaleur marché.

## Phase D — Arène entretien
- simulation ;
- boss fights ;
- préparation.

## Phase E — Système de progression
- doctrines ;
- templates ;
- spécialisations ;
- meta-progression.

## Phase F — Mobile compagnon
- alertes ;
- validation ;
- coaching rapide ;
- journal condensé.

---

## 25. Conclusion

La meilleure direction pour FastJobCrawler n’est pas de “rendre un dashboard plus joli”.  
C’est de faire un **véritable jeu de stratégie/RPG de commandement**, branché sur le moteur réel d’automatisation de recherche d’emploi.

Le jeu doit donner forme à la réalité suivante :

- une machine cherche partout ;
- une machine optimise ;
- une machine candidate à grande échelle ;
- une machine suit ;
- une machine apprend ;
- le joueur pilote, décide, prépare et remporte les épreuves décisives.

Le bon produit final doit donner le sentiment suivant :

> le marché de l’emploi n’est plus un mur opaque ; c’est une carte conquérable.

---

## 26. Traduction produit immédiate en noms d’écrans

Pour éviter de rester abstrait, voici une proposition concrète de structure :

- **QG** : vue générale
- **Carte** : couverture mondiale
- **Quêtes** : opportunités
- **Forge** : CV, lettres, mails
- **Campagnes** : envois et doctrines
- **Journal** : événements et suivi
- **Arène** : entretiens
- **Laboratoire** : paramètres avancés
- **Profil** : build candidat

---

## 27. Priorités de production

Si un agent IA doit implémenter cela efficacement, les priorités sont :

1. nomenclature produit claire ;
2. wireframes jouables et lisibles ;
3. HUD et navigation ;
4. système de quêtes ;
5. système de campagnes ;
6. forge ;
7. journal vivant ;
8. carte ;
9. arène entretien ;
10. couche cosmétique plus riche.

Le style pixel art est un excellent choix parce qu’il permet une forte identité à coût raisonnable.

---

## 28. Livrables à produire ensuite

Après ce document, les livrables utiles sont :

1. arborescence complète des écrans ;
2. wireframes texte écran par écran ;
3. dictionnaire de navigation ;
4. HUD détaillé ;
5. système de ressources détaillé ;
6. boucle de gameplay détaillée minute par minute ;
7. backlog d’implémentation pour Codex / Copilot ;
8. guide de direction artistique pixel art ;
9. liste d’assets minimum ;
10. microcopy complète.

