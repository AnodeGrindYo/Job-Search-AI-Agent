# Audit UX local de FastJob

Date: 2026-06-14

Statut: audit produit, sans correction de code.

Tracking de rattachement: INIT-0149 pour la surface demo/UI, INIT-0114 pour CV/import/onboarding, INIT-0154 pour genericite stricte et absence de donnees cachees, INIT-0155/INIT-0158 pour separation utilisateur/admin/secrets.

## Objectif

Evaluer l'interface locale comme un vrai utilisateur qui veut deleguer sa recherche d'emploi a un agent IA. Le produit doit reduire la charge mentale, le stress et les manipulations manuelles. L'utilisateur doit pouvoir inspecter et reprendre le controle, mais le chemin normal doit etre: je donne un minimum d'informations, l'agent comprend, prepare, optimise et execute en masse sous consentement clair.

## Methode

Parcours testes sur l'UI servie par `python dev.py serve` a `http://127.0.0.1:8420`, puis reprise en workspace isole a `http://127.0.0.1:8421` avec une base neuve sous `.tmp/uiux-real-user-root`.

Deux etats ont ete observes:

- mode beta sans token: toutes les routes retombent sur la connexion;
- mode local explicite avec `FASTJOBCRAWLER_LOCAL_DEV_MODE=1`: parcours authentifie en tant que `Local Dev User`, administrateur, onboarding incomplet.

Collecte initiale realisee par navigation navigateur automatisee legere, sans screenshots massifs apres crash machine, puis reprise sous forme d'audit visuel viewport par viewport. Les captures inspectees correspondent a ce qu'un utilisateur voit effectivement au premier ecran, sans scroller: login desktop/mobile, assistant desktop/mobile, dashboard, CV chat, CV import, onboarding, profil, autopilot, candidatures, formulaires ATS, admin desktop/mobile.

Les observations ci-dessous ne sont donc pas uniquement une lecture de code ou de texte extrait: elles incluent la hierarchie visuelle, la densite, les signaux de confiance, les actions evidentes et le ressenti utilisateur.

Une deuxieme passe a ensuite utilise l'application comme un utilisateur final: import de vrais CV du dataset local, collage de CV pour contourner l'echec d'import, creation d'une source d'offres, lancement d'un scan, consultation des offres, puis tentative via l'auto-pilote. Cette passe a teste plusieurs profils au lieu d'un seul persona developpeur:

- data / analytics engineer;
- operations manager;
- accountant / finance assistant.

## Synthese critique

L'interface montre de bonnes intentions, notamment un assistant central, des consentements, des dry-runs et une promesse d'automatisation massive. Mais le parcours actuel contredit souvent cette promesse:

- l'utilisateur arrive dans une UI de beta/developpement, pas dans un produit fini;
- le mode local expose des donnees personnelles existantes et des volumes massifs avant meme que l'utilisateur ait configure son profil;
- l'app dit que l'onboarding est incomplet tout en affichant un profil Serge Molina, des competences, des offres, des candidatures et des lettres existantes;
- le premier contact demande trop d'informations d'un coup;
- l'import de CV existe mais n'est pas propose comme chemin naturel des le debut;
- des surfaces admin et operations sont visibles a l'utilisateur local;
- trop de libelles, de tirets typographiques et de concepts techniques donnent une impression d'outil interne;
- plusieurs parcours demandent a l'utilisateur de copier-coller du HTML, des CV ou des listes alors que le produit doit justement eviter ces taches.

La passe "vrai utilisateur" aggrave ce constat: avec une base fraiche, un utilisateur n'arrive pas a accomplir le parcours fondamental `CV -> profil -> recherche d'offres -> opportunites`. Les vrais PDF testes ne produisent aucun texte, le fallback par collage de texte tombe sur une erreur 500, la creation d'une source suivie d'un scan ne cree aucune offre visible, et l'auto-pilote ne donne pas de resultat ni d'explication exploitable. Le produit montre une promesse d'agent autonome, mais le chemin principal ressemble encore a une console d'operations inachevee.

## Parcours reel utilisateur avec CV et recherche

### Conditions de test

Pour eviter de polluer les donnees existantes du workspace local, cette passe a ete faite sur un root isole `.tmp/uiux-real-user-root`, avec une base SQLite neuve et l'UI servie sur `http://127.0.0.1:8421` en `FASTJOBCRAWLER_LOCAL_DEV_MODE=1`.

Le test n'a pas utilise d'API interne pour accomplir les actions produit: les actions ont ete faites par l'interface, comme un utilisateur humain le ferait. Les controles ponctuels en base et logs serveur ont seulement servi a comprendre pourquoi l'UI restait bloquee ou silencieuse.

Profils et CV utilises:

- Data Science: `data/cv_dataset/download_cache/hadikp__resume_data_pdf/Resumes PDF/Data Science/0.pdf`;
- Operations Manager: `data/cv_dataset/download_cache/hadikp__resume_data_pdf/Resumes PDF/Operations Manager resumes/Image_1.pdf`;
- Accountant: `data/cv_dataset/download_cache/hadikp__resume_data_pdf/Resumes PDF/Accountant/0.pdf`;
- fallback texte colle: CV synthetiques realistes pour data engineer, operations manager et accountant, afin de tester l'etape suivante quand les PDF echouent.

### Parcours 1: importer un vrai CV PDF

Action utilisateur: ouvrir `CV`, cliquer sur `Importer un CV`, choisir un PDF du dataset, cliquer sur `Convertir le fichier`.

Resultat observe pour les trois profils testes: l'interface affiche `CV file conversion produced no text.`

Impact UX: l'utilisateur qui donne son CV, donc qui fait exactement ce que le produit devrait encourager, se retrouve bloque apres une phrase technique en anglais. Le test prouve seulement que la conversion MarkItDown actuelle a produit zero texte sur ces fichiers, pas que le format est impossible a lire ni qu'il faut changer de technologie. L'UI ne donne pas de diagnostic humain, pas d'explication sur la cause probable, pas de fallback guide, pas meme une sauvegarde claire du fichier pour traitement plus tard.

Ce que l'utilisateur comprend: "mon CV ne marche pas" ou "l'application est cassee". Pour une personne deja stressee par la recherche d'emploi, c'est une sortie de parcours immediate.

Corrections UX necessaires:

- diagnostiquer correctement les echecs MarkItDown: fichier sans texte extrait, format mal supporte, dependance manquante, fichier image, erreur de configuration;
- expliquer en francais simple ce qui s'est passe;
- proposer immediatement une alternative: reessayer un autre fichier, coller un LinkedIn, fournir le texte, ou repondre a 3 questions courtes;
- ne pas mettre le collage brut comme equivalent principal, mais comme secours accompagne;
- conserver une trace "CV recu, extraction a reprendre" au lieu de remettre l'utilisateur a zero.

### Parcours 2: contourner par collage de CV texte

Action utilisateur: coller un CV texte complet dans `Coller le texte de mon CV`, cliquer sur `Continuer`, relire, puis cliquer sur `Extraire et enrichir mon profil`.

Resultat observe pour les trois profils testes: l'etape de relecture existe, mais l'extraction echoue avec `Erreur HTTP 500`.

Diagnostic technique observe cote serveur: l'appel au modele local Ollama renvoie `HTTP Error 404: Not Found`. L'UI ne montre pas cette cause.

Impact UX: meme l'utilisateur qui accepte le fallback penible du copier-coller ne peut pas terminer son profil. L'erreur 500 est une erreur de developpeur, pas une information utilisateur. Elle ne dit pas si le modele est absent, si le CV est trop long, si l'app peut continuer sans IA, ni si les donnees collees ont ete sauvegardees.

Ce que l'utilisateur comprend: "j'ai donne toutes mes informations personnelles a l'app, puis elle a plante". C'est un probleme de confiance, pas seulement un bug.

Corrections UX necessaires:

- faire un preflight modele local avant d'inviter l'utilisateur a coller son CV;
- afficher un message humain si Ollama ou le modele attendu est indisponible;
- sauvegarder le texte colle comme brouillon avant extraction;
- proposer une extraction degradee sans IA ou une saisie guidee minimale;
- ne jamais exposer `Erreur HTTP 500` dans un parcours utilisateur final;
- permettre de reprendre exactement au meme endroit apres correction.

### Parcours 3: chercher une offre depuis l'UI

Action utilisateur: aller dans `Sources d'offres`, ajouter une source active nommee `RemoteOK Python jobs` avec l'URL `https://remoteok.com/remote-python-jobs`, ouvrir la source, tester un scan en simulation, puis decocher la simulation et lancer un vrai scan. Ensuite, ouvrir `Offres collectees`.

Resultat observe:

- la source est bien creee;
- le dry-run ne donne qu'un retour tres faible de type `Scan simule (dry-run)`;
- le scan reel ne produit aucune offre visible;
- le detail de source reste avec `Offres collectees 0`, `Dernier controle --`, `Fiabilite --`;
- la page offres affiche `Aucune offre ne correspond a ces criteres` et conseille d'elargir les filtres ou de lancer un scan depuis l'auto-pilote;
- aucun resultat persistant comprehensible n'est visible apres navigation.

Impact UX: l'utilisateur a essaye de "chercher un emploi", mais le produit lui demande de savoir ce qu'est une source, de connaitre une URL exploitable, de comprendre dry-run versus scan reel, puis ne lui explique pas pourquoi rien n'est apparu. Le parcours n'a pas transforme la recherche d'emploi en automatisation; il a transforme l'utilisateur en operateur de crawler.

Corrections UX necessaires:

- ne pas demander a un utilisateur final d'ajouter une URL source pour commencer;
- proposer un assistant "je cherche quoi, ou, en remote ou non" puis choisir les sources automatiquement;
- rendre le resultat de scan persistant, lisible et actionnable;
- distinguer clairement "aucune offre trouvee", "source inaccessible", "parseur non disponible", "scan en cours", "scan echoue";
- afficher les prochaines actions concretes: changer mots-cles, ajouter region, essayer autres sources, attendre fin du scan.

### Parcours 4: lancer l'auto-pilote

Action utilisateur: ouvrir `Auto-pilote`, garder le mode simulation recommande, cliquer sur `Scanner`, attendre, puis consulter l'etat.

Resultat observe:

- l'interface affiche un spinner ou revient a `idle`;
- le profil reste a 14%;
- les opportunites restent a 0;
- la source active est comptee, mais aucun run visible n'apparait;
- aucune explication ne dit si le scan est en cours, termine, bloque par profil incomplet, bloque par source, ou echoue.

Impact UX: le bouton naturel du produit, celui qui devrait incarner la promesse "je m'en occupe", ne donne pas de resultat comprehensible. L'utilisateur ne peut pas savoir s'il doit attendre, corriger son profil, ajouter une source, changer de mode, ou abandonner.

Corrections UX necessaires:

- chaque commande auto-pilote doit creer une entree visible dans un journal;
- afficher un etat de blocage explicite si le profil est trop incomplet;
- expliquer les prerequis avant de lancer: "il me manque votre metier cible et votre zone";
- fournir un resultat meme negatif: sources testees, offres trouvees, erreurs, prochaine action;
- eviter de promettre "des centaines de candidatures" tant que le chemin scan -> offres -> tri -> preparation n'est pas utilisable.

### Conclusion de parcours

Le parcours critique n'est pas seulement perfectible: il est actuellement interrompu a plusieurs etapes independantes. Un nouvel utilisateur avec un CV reel ne peut pas se rendre jusqu'a une premiere liste d'offres depuis l'interface locale fraiche.

La priorite produit devrait donc etre de rendre robuste un seul chemin simple:

1. importer ou fournir un CV;
2. obtenir un profil minimal meme en mode degrade;
3. exprimer une recherche en langage humain;
4. lancer une collecte comprehensible;
5. afficher des offres ou expliquer l'absence d'offres;
6. preparer des candidatures en simulation, sans action reelle non consentie.

## Audit visuel ecran par ecran

### Login desktop et mobile

Ressenti utilisateur: propre visuellement, mais bloque. La carte est centre, sombre, tres "beta privee". Il n'y a pas de chemin humain si l'utilisateur n'a pas de cle: pas de creation de compte, pas de "j'ai une invitation", pas de contact, pas de recuperation. Le lien "Reessayer en mode local" ressemble a un outil de developpeur laisse dans le produit.

Probleme d'experience: l'utilisateur commence par une impasse administrative. Il ne comprend pas comment entrer, alors que le produit promet de supprimer la friction.

Correction UX:

- remplacer le login beta par un vrai parcours invitation/creation de compte;
- cacher le mode local hors build developpeur;
- ajouter un mode demo propre si on veut laisser essayer sans compte.

### Assistant home desktop

Ressenti utilisateur: beaucoup d'espace vide, peu de guidage utile. Le message d'accueil est long, tres dense, et la premiere vraie action visible est "Construire mon CV avec l'IA". L'import CV n'est pas dans le premier choix. Le champ chat est tout en bas, petit, visuellement gris/desactive, et les suggestions "lance l'auto-pilote" arrivent avant que le profil soit etabli.

Probleme d'experience: l'ecran ne donne pas l'impression "je m'occupe de tout". Il dit plutot "explique-moi ton profil". Le produit commence par demander un effort cognitif.

Correction UX:

- faire du premier ecran une decision simple: "Importer mon CV", "J'ai un LinkedIn", "Je veux repondre a 3 questions";
- remplacer le paragraphe par une phrase courte et rassurante;
- mettre une dropzone CV ou un bouton fichier directement dans le chat;
- ne proposer l'auto-pilote qu'apres validation du profil et du consentement.

### Assistant home mobile

Ressenti utilisateur: le long message devient un bloc compact difficile a lire. Le badge "Moteur actif" est visible avant toute comprehension. Les actions principales sont dans des cartes, puis des chips, puis un champ chat minuscule. Le mobile donne une impression d'interface reduite, pas de parcours simplifie.

Probleme d'experience: le premier ecran mobile est trop dense pour un moment de stress. Le produit devrait etre encore plus doux et plus direct sur mobile.

Correction UX:

- afficher un seul CTA principal au-dessus de la ligne de flottaison: "Importer mon CV";
- masquer "Moteur actif" tant que l'utilisateur n'a pas configure son espace;
- remplacer le message long par une serie progressive de micro-etapes.

### Dashboard

Ressenti utilisateur: le bandeau dit "Terminez votre profil", mais l'ecran affiche immediatement 1539 offres collectees, 831 compatibles, 742 candidatures lancees, 904 entreprises suivies, 2209 sources actives. Deux cartes indiquent "running". Visuellement, ce n'est pas un accueil: c'est une salle de controle deja en marche.

Probleme d'experience: contradiction frontale entre "profil incomplet" et "moteur actif avec candidatures lancees". Cela produit un signal de danger: "l'application a agi sans moi".

Correction UX:

- si onboarding incomplet, le dashboard doit etre un etat de demarrage, pas un cockpit rempli;
- afficher les gros compteurs seulement apres confirmation que les donnees appartiennent a l'utilisateur;
- ajouter un etat "donnees de demo" tres explicite si les chiffres sont des exemples.

### Page CV - onglet chat

Ressenti utilisateur: au premier rendu observe, la carte principale montre "Chargement..." dans un grand panneau vide. Les onglets existent, mais l'utilisateur attend sans savoir quoi faire. Il n'y a pas de raccourci visuel vers l'import dans le panneau actif.

Probleme d'experience: l'action la plus importante de l'app est fragile au chargement. Si le chat met du temps, l'utilisateur est bloque dans une carte vide.

Correction UX:

- afficher immediatement des options fallback: "Importer mon CV", "Coller LinkedIn", "Repondre a une question";
- remplacer le spinner par un skeleton ou un message d'action;
- ne pas faire dependre le premier pas d'un chargement chat.

### Page CV - onglet import

Ressenti utilisateur: deux cartes egales: "Coller le texte de mon CV" et "Importer un fichier". Le copier-coller est visuellement aussi important que l'import fichier. Le choix de fichier est un petit input natif, sans zone de depot. Le bouton "Convertir le fichier" est loin d'une experience moderne d'import.

Probleme d'experience: l'import donne l'impression d'un formulaire technique. L'utilisateur doit comprendre le workflow au lieu de simplement deposer son CV.

Correction UX:

- creer une grande zone drag and drop au centre;
- mettre "coller le texte" en lien secondaire;
- apres depot, montrer "j'analyse votre CV" puis une synthese editable;
- eviter les details MarkItDown dans le parcours principal.

### Onboarding

Ressenti utilisateur: structure claire, mais scolaire. L'utilisateur voit une progression 1/5 puis deux grands champs vides. Les exemples sont longs et orientes profil dev. Il n'y a pas d'option "je ne sais pas", "passer", "faire court", "utiliser mon CV".

Probleme d'experience: pour une personne traumatisee par le travail ou la recherche d'emploi, cette page ressemble a un devoir. Elle demande de raconter son parcours et sa formation au lieu de proposer un accompagnement doux.

Correction UX:

- commencer par une question ultra simple: "Avez-vous deja un CV ?";
- proposer des reponses rapides et modifiables;
- ajouter "Je ne sais pas quoi repondre" et "Passer cette question";
- deplacer l'onboarding long en mode avance ou en correction apres import.

### Profil

Ressenti utilisateur: rupture de confiance immediate. Le topbar dit `Local Dev User`, mais le formulaire affiche `Serge` `Molina`, un profil hybride, des competences IA/ML et des champs personnels. Visuellement, c'est impossible a ignorer.

Probleme d'experience: l'utilisateur voit les donnees de quelqu'un d'autre dans "mon profil". C'est un probleme de confiance, privacy et isolation avant meme d'etre un probleme de design.

Correction UX:

- bloquer l'acces profil si les donnees existantes ne sont pas explicitement confirmees;
- afficher un ecran "Ce workspace contient deja un profil: Serge Molina. Est-ce le votre ?";
- proposer reinitialiser/importer/migrer, sans exposer plus de donnees.

### Auto-pilote

Ressenti utilisateur: l'ecran est impressionnant mais anxiogene. "Votre machine a candidatures", `running`, 86%, "profil pret", 831 opportunites, 241 brouillons, 501 campagnes envoyees, "Donnees reelles". Les commandes Scanner/Trier/Preparer ressemblent a des boutons de production.

Probleme d'experience: l'utilisateur ne se sent pas protege. Le badge simulation existe, mais il est petit compare aux signaux "running" et "campagnes envoyees". L'ecran suggere que l'agent agit deja.

Correction UX:

- remplacer "running" par un etat humain: "En pause jusqu'a votre confirmation" pour un nouveau profil;
- distinguer tres fortement simulation, brouillon, envoi reel;
- deplacer les commandes techniques dans un mode expert;
- mettre en premier "Voir le plan avant toute action".

### Candidatures

Ressenti utilisateur: l'utilisateur voit une table de candidatures `sent`, email, dates d'envoi, entreprises allemandes, resultats vides. Cela arrive alors que le profil est incomplet et local. Visuellement, c'est le pire endroit pour decouvrir que l'app contient des actions passees.

Probleme d'experience: l'utilisateur peut croire que des candidatures ont vraiment ete envoyees en son nom, ou au nom de quelqu'un d'autre. La promesse "rien sans votre accord" devient peu credible.

Correction UX:

- masquer les candidatures existantes tant que le workspace n'est pas confirme;
- afficher un journal de preuve "envoi reel / simulation / import historique";
- ne pas montrer `sent` sans preuve et consentement associes.

### Formulaires ATS

Ressenti utilisateur: l'ecran demande de copier le HTML de la page avec clic droit. Les champs "URL", "plateforme", "code HTML" donnent une interface d'outil technique.

Probleme d'experience: ce n'est pas une experience utilisateur finale. C'est un outil de developpeur ou d'operateur.

Correction UX:

- proposer "Donnez-moi le lien de l'offre";
- laisser l'agent analyser ou expliquer pourquoi il ne peut pas;
- garder le collage HTML dans un panneau debug/admin.

### Console admin desktop et mobile

Ressenti utilisateur: la console admin est parfaitement accessible dans la navigation. Elle permet de creer un compte beta, generer une cle, voir les comptes, desactiver, revoquer. Sur mobile, elle reste pleinement utilisable.

Probleme d'experience: l'utilisateur est expose a des actions d'operateur qui n'ont rien a faire dans son produit. C'est aussi un risque de support et de securite.

Correction UX:

- aucune navigation admin pour un compte utilisateur;
- role local-dev non admin par defaut;
- console admin separee ou URL operateur distincte.

## Constats P0

### 1. Connexion beta inutilisable sans identifiants

Observation: en mode beta normal, la page demande une "Cle d'acces" et affiche "Pas encore de cle ? L'acces est sur invitation pendant la beta privee." Le seul secours visible est "Reessayer en mode local".

Impact: un beta testeur web ne sait pas comment creer un compte, recuperer une cle, demander une invitation ou comprendre qui doit lui fournir l'acces. Le bouton local n'a pas de sens pour un vrai utilisateur web.

Correction recommandee:

- remplacer "Reessayer en mode local" par une action masquee hors environnement dev;
- ajouter un flux explicite "J'ai recu une invitation", "Demander un acces", "Creer mon compte beta" selon le modele produit;
- fournir un mode demo propre, sans donnees personnelles et clairement separe du mode local developpeur.

### 2. Donnees personnelles prechargees sous un faux utilisateur

Observation: `/auth/me` retourne `Local Dev User`, onboarding incomplet. Pourtant la base locale contient `user_profile` avec `first_name=Serge`, `last_name=Molina`, email, telephone, adresse Toulouse et competences. L'UI affiche aussi 1539 offres, 831 compatibles, 742 candidatures et des lettres existantes.

Impact: l'utilisateur perd immediatement confiance. Il voit des donnees qui ne sont pas les siennes, sans alerte, et l'app lui demande quand meme de construire son CV. Cela donne l'impression d'une fuite de donnees et d'une isolation multi-utilisateur non fiable.

Correction recommandee:

- au premier lancement local/beta, detecter toute donnee existante non attribuable au compte courant;
- bloquer l'UI personnelle tant que le workspace n'est pas choisi, nettoye, importe ou migre;
- separer strictement "demo seed", "donnees developpeur", "donnees utilisateur";
- ne jamais afficher de vrais noms, emails, telephones ou candidatures dans un workspace generique.

### 3. Onboarding incoherent avec l'etat reel

Observation: l'assistant dit "Pour candidater juste a votre place, je dois d'abord comprendre votre profil", mais les pages Profil, Offres, Candidatures et Dashboard affichent deja un profil, des offres triees et des candidatures envoyees.

Impact: l'utilisateur ne sait plus ce qui est vrai. L'app dit "on n'a pas votre profil" tout en montrant qu'elle agit deja pour quelqu'un. C'est anxiogene dans un domaine ou l'utilisateur veut de la securite et du controle.

Correction recommandee:

- creer un etat "workspace contient deja des donnees" avant l'assistant;
- si profil existant: proposer "C'est mon profil", "Importer un autre CV", "Reinitialiser ce workspace", "Ouvrir en mode demo";
- ne pas afficher les compteurs et candidatures tant que la propriete des donnees n'est pas confirmee.

### 4. Acces admin visible a l'utilisateur

Observation: en local-dev, l'utilisateur est `is_admin=true`. La navigation affiche "Console admin", "Decouverte", "Exports & Sheets". `/admin` permet de creer des comptes beta, generer des cles, voir les comptes, desactiver, revoquer les sessions.

Impact: un utilisateur final n'a rien a faire dans ces surfaces. Cela expose des concepts sensibles, cree de la confusion et augmente les risques de mauvaise manipulation.

Correction recommandee:

- ne jamais rendre un utilisateur final admin par defaut;
- creer un mode dev/operator separe, avec URL ou build distinct;
- cacher entierement les routes admin cote UI et verifier les roles cote API;
- transformer les surfaces utiles en vues utilisateur simplifiees, par exemple "Mes exports" sans Google Sheets operateur.

## Constats P1

### 5. Premier message trop lourd et trop engageant

Observation: l'assistant ouvre avec: automatiser la recherche, preparer et envoyer des centaines de candidatures, comprendre le profil, commencer par le CV. Le bouton "Construire mon CV avec l'IA" mene a un chat qui demande d'un coup: metier, postes passes, entreprise, duree, actions, formation.

Impact: pour une personne stressee par la recherche d'emploi, c'est trop frontal. Le produit demande "racontez toute votre vie professionnelle" au lieu de reduire l'effort.

Correction recommandee:

- proposer d'abord des chemins bas effort: "Importer mon CV", "J'ai juste un LinkedIn", "Je veux repondre en 2 minutes", "Je ne sais pas par ou commencer";
- decomposer la collecte en micro-questions rassurantes;
- afficher un bouton "Passer, l'agent fera avec ce qu'il a";
- dire clairement que l'utilisateur pourra corriger plus tard.

### 6. Import CV pas assez central

Observation: sur la home, l'action principale est "Construire mon CV avec l'IA"; l'import n'est visible qu'apres navigation dans l'onglet CV. L'intent chat sait proposer "Importer un CV", mais pas le premier ecran.

Impact: l'utilisateur qui a deja un CV doit chercher. Or importer un CV existant est probablement le chemin le plus simple, le plus rassurant et le moins fatigant.

Correction recommandee:

- mettre "Importer mon CV" comme premiere action du premier ecran;
- proposer "glisser-deposer un PDF/DOCX" directement dans la home ou dans le chat;
- apres import, afficher une synthese simple: "J'ai trouve X experiences, Y competences, Z preferences manquantes".

### 7. Import CV trop manuel

Observation: l'onglet import affiche deux cartes: "Coller le texte de mon CV" et "Importer un fichier". Le champ fichier est un input standard, sans zone drag and drop. Le collage de texte est mis au meme niveau que l'import fichier.

Impact: copier-coller le texte d'un CV est une experience mediocre. Le geste naturel est de glisser un fichier ou de cliquer dans une zone claire.

Correction recommandee:

- remplacer les deux cartes par une grande zone dropzone: "Deposez votre CV ici";
- garder le collage texte en option secondaire "Je n'ai pas de fichier";
- supporter PDF, DOCX, ODT, TXT, MD avec feedback de conversion;
- ajouter un etat "analyse en cours" et une previsualisation lisible.

### 8. Zone de saisie chat non adaptee aux reponses longues

Observation mesuree: le textarea a `rows=1`, `clientHeight=42`, puis apres 5 lignes `scrollHeight=121` mais `clientHeight=42`. Le champ ne grandit pas.

Impact: l'utilisateur doit rediger des reponses longues dans une boite minuscule. C'est particulierement mauvais pour l'onboarding CV, qui demande des paragraphes.

Correction recommandee:

- auto-resize du textarea jusqu'a 6 ou 8 lignes;
- composer inspire ChatGPT: piece jointe, bouton envoyer iconique, retour ligne confortable, mobile stable;
- pour les formulaires longs, proposer aussi une vue editeur plein format.

### 9. Suggestions chat prematurees

Observation: meme onboarding incomplet, le hint affiche "Par exemple : lance l'auto-pilote, mes offres, construis mon CV".

Impact: proposer l'auto-pilote et les offres avant d'avoir verifie le profil brouille le parcours. Cela pousse vers des actions anxiogenes et non pertinentes.

Correction recommandee:

- suggestions contextuelles selon etat: nouveau profil -> "Importer mon CV", "Repondre a 3 questions", "Voir ce que l'agent peut faire";
- auto-pilote seulement apres profil valide et consentements;
- si donnees existantes, proposer d'abord "Verifier que ce sont mes donnees".

### 10. Ton trop industriel pour un produit anti-stress

Observation: nombreuses expressions orientee machine: "machine a candidatures", "en forge", "campagnes envoyees", "Moteur actif", "Commandes rapides", "Scanner", "Trier", "Preparer". Certaines sont utiles pour un operateur, moins pour un utilisateur fragile ou fatigue.

Impact: le produit peut paraitre froid, technique et massif. La promesse "je reduis ta charge mentale" est affaiblie par un vocabulaire de cockpit.

Correction recommandee:

- distinguer mode simple et mode controle avance;
- mode simple: "FastJob travaille pour vous", "Voir les actions prevues", "Mettre en pause", "Changer mes limites";
- garder "sources", "dry-run", "crawler", "ATS" dans un tiroir avance.

### 11. Microcopy avec tirets longs et encodage fragile

Observation: l'UI contient beaucoup de tirets typographiques longs dans les textes visibles. Plusieurs fichiers sources affichent aussi des sequences mojibake dans le terminal (`Ã©`, `â€”`, etc.), meme si le navigateur rend souvent correctement.

Impact: les tirets longs donnent une signature redactionnelle artificielle pour certains utilisateurs. Les problemes d'encodage compliquent la maintenance et risquent de ressortir dans logs, exports ou environnements Windows.

Correction recommandee:

- remplacer les tirets longs de prose par ponctuation naturelle ou tiret simple;
- ajouter une passe microcopy "humain francais courant";
- verifier l'encodage UTF-8 des fichiers UI et des sorties CLI;
- eviter les textes trop marketing ou trop "assistant IA".

## Constats P2

### 12. Dashboard contradictoire avec l'onboarding

Observation: le Dashboard affiche "Terminez votre profil" puis des volumes massifs: 1539 offres, 831 compatibles, 742 candidatures lancees, moteur running.

Impact: l'utilisateur ne comprend pas comment le moteur a pu faire tout cela sans profil complet.

Correction recommandee:

- si onboarding incomplet, afficher un dashboard d'accueil vide ou explicatif;
- masquer les donnees existantes jusqu'a confirmation de workspace;
- afficher "exemple demo" seulement si c'est explicitement une demo.

### 13. Candidatures existantes peu rassurantes

Observation: la page Candidatures liste des envois et brouillons, mais certaines lettres contiennent encore des placeholders comme `[Your Full Name]`, `[Your Contact Information]`.

Impact: cela contredit la promesse de candidatures optimisees et pretes. Si l'utilisateur pense que des candidatures ont ete envoyees avec placeholders, la confiance s'effondre.

Correction recommandee:

- detecter et bloquer toute lettre avec placeholders;
- afficher un statut "incomplete" et une raison claire;
- ne jamais compter comme "envoyee" une candidature dont les documents ne sont pas complets.

### 14. Trop de donnees techniques dans la navigation principale

Observation: la sidebar expose "Sources d'offres", "Decouverte", "Formulaires ATS", "Statistiques", "Exports & Sheets", "Console admin".

Impact: l'utilisateur est force de comprendre l'architecture interne. Cela augmente la charge mentale.

Correction recommandee:

- navigation utilisateur par intention: "Accueil", "Ce que FastJob prepare", "Candidatures", "Mes infos", "Controle";
- regrouper technique dans "Avance" ou "Mode expert";
- cacher Google Sheets tant qu'un utilisateur n'a pas explicitement choisi cet export.

### 15. Formulaires ATS demandent de copier du HTML

Observation: la page Formulaires demande "Copiez le HTML de la page (clic droit -> afficher le code source)".

Impact: c'est une tache technique et rebutante. Un utilisateur final ne doit pas manipuler du HTML pour postuler.

Correction recommandee:

- proposer une URL et laisser l'agent analyser en dry-run;
- si l'analyse automatique est impossible, afficher "Cette plateforme necessite une intervention manuelle" avec etapes simples;
- reserver le collage HTML a un mode debug.

### 16. Decouverte et sources ressemblent a des consoles operateur

Observation: les pages Sources et Decouverte exposent types internes, statuts, confiance, score IA, promotions, seed/pending/broken.

Impact: utile pour debug, mais hors parcours utilisateur normal. L'utilisateur veut savoir "l'agent cherche assez large ?" et "ou va-t-il candidater ?", pas gerer un catalogue.

Correction recommandee:

- transformer en vue simple "Ou FastJob cherche";
- montrer des zones, metiers, plateformes et exclusions comprehensibles;
- garder la table technique pour admin uniquement.

### 17. Actions dangereuses pas assez contextualisees

Observation: Auto-pilote affiche des commandes rapides "Scanner", "Trier", "Preparer", "Pause", "Reprendre" avec dry-run coche. Le moteur est "running" alors que l'onboarding est incomplet.

Impact: l'utilisateur peut avoir peur qu'une action parte vraiment. Le dry-run est un terme technique.

Correction recommandee:

- remplacer "dry-run" par "simulation, rien ne sera envoye";
- afficher une barriere claire: "Aucun envoi possible tant que vous n'avez pas confirme votre profil et vos limites";
- mode simple: un bouton "Laisser FastJob preparer un plan" avant toute execution.

### 18. Mobile: menu admin et surfaces avancees toujours accessibles

Observation: en mobile, l'assistant affiche aussi des liens vers toutes les routes, y compris Console admin dans le menu.

Impact: sur petit ecran, la navigation avancee surcharge encore plus le parcours. L'utilisateur mobile devrait avoir un chemin ultra simple.

Correction recommandee:

- bottom nav minimal: Assistant, Candidatures, Controle, Profil;
- menu avance derriere un bouton "Plus";
- admin jamais visible pour compte utilisateur.

### 19. Etats vides pas toujours orientes action

Observation: Entretiens et Retours affichent des etats vides corrects, mais ils restent des pages separees dans la navigation. Pour un nouvel utilisateur, cela ajoute des destinations mortes.

Impact: surcharge cognitive.

Correction recommandee:

- masquer les sections sans utilite tant que le parcours ne les active pas;
- integrer les entretiens et retours dans le fil de suivi des candidatures;
- faire apparaitre ces pages quand il existe au moins une donnee ou une prochaine action.

### 20. Trop peu d'explication sur le consentement reel

Observation: plusieurs textes disent "sans jamais rien envoyer sans votre accord", mais les ecrans montrent deja des candidatures "sent" et des campagnes envoyees.

Impact: l'utilisateur ne sait pas ce qui a ete envoye, simule, importe, ou seulement present dans la base.

Correction recommandee:

- introduire un journal "ce qui a vraiment ete envoye";
- distinguer visuellement "simulation", "brouillon", "pret", "envoye reel";
- au premier lancement, afficher "Aucun envoi reel ne partira sans cette confirmation".

## Parcours cible recommande

### Premier lancement

1. Accueil sobre: "FastJob peut prendre en charge votre recherche. Commencez par importer votre CV ou repondre a 3 questions."
2. Choix principal: "Importer mon CV" avec drag and drop.
3. Choix alternatif: "Je n'ai pas de CV, guidez-moi doucement."
4. Detection de donnees existantes: "Ce workspace contient deja des donnees. Sont-elles a vous ?"
5. Resume de ce que l'agent a compris, avec corrections faciles.
6. Definition des limites: metiers, lieux, remote, exclusions, volume, consentement.
7. Plan d'action: "Je vais chercher X offres, preparer Y candidatures, rien ne sera envoye sans validation."
8. Lancement en simulation par defaut.
9. Passage a l'envoi reel seulement apres consentement explicite et preuves previsualisees.

### Navigation cible

- Accueil: assistant et prochaine action.
- Candidatures: tout ce qui est prepare, envoye, a relancer, repondu.
- Controle: pause, limites, consentements, journal.
- Profil: CV, preferences, informations personnelles.
- Avance: sources, exports, stats, formulaires, admin uniquement si role operateur.

## Backlog recommande

### Priorite immediate

1. Masquer le mode local et les routes admin hors environnement dev.
2. Ajouter un ecran de detection de workspace existant.
3. Mettre "Importer mon CV" au centre du premier ecran.
4. Ajouter drag and drop CV.
5. Corriger le composer chat auto-resize.
6. Remplacer les suggestions prematures de l'assistant.
7. Bloquer/alerter sur donnees Serge/local-dev avant tout affichage personnel.
8. Revoir les libelles avec une passe anti-stress et anti-jargon.
9. Corriger le parcours CV reel: diagnostic MarkItDown explicite, message francais, fallback guide.
10. Ajouter un preflight modele local avant extraction CV et remplacer les erreurs 500 par des erreurs utilisateur actionnables.
11. Sauvegarder le CV colle comme brouillon avant extraction, meme si l'IA locale echoue.
12. Rendre le bouton `Scanner` de l'auto-pilote observable: run cree, statut, erreur, prochaine action.

### Priorite suivante

1. Recomposer la navigation autour des intentions utilisateur.
2. Creer un mode simple et un mode avance.
3. Sortir les surfaces sources/decouverte/admin de la navigation utilisateur.
4. Clarifier partout simulation, brouillon, pret, envoye reel.
5. Supprimer le collage HTML du parcours principal.
6. Ajouter une page "journal de confiance" avec toutes les actions reelles.
7. Nettoyer les placeholders dans lettres et statuts de candidatures.
8. Verifier encoding UTF-8 et remplacer les tirets typographiques non necessaires.
9. Remplacer l'ajout manuel de sources par un assistant de recherche d'emploi en langage naturel.
10. Persister et expliquer les resultats de scan: sources testees, erreurs, offres trouvees, prochaine action.
11. Ajouter des etats vides utiles sur `Offres`: "je n'ai pas encore cherche", "le scan a echoue", "aucune offre trouvee", au lieu d'un message generique.
12. Ne plus mettre en avant la promesse de candidatures massives tant que le parcours minimal CV -> profil -> offres n'est pas fiable.

## Validation effectuee

- Serveur local relance avec `FASTJOBCRAWLER_LOCAL_DEV_MODE=1`.
- `GET /api/v1/health` retourne `{"status":"ok"}`.
- `GET /api/v1/auth/me` retourne `Local Dev User`, admin, local-dev, onboarding incomplet.
- Parcours UI observes: assistant, dashboard, onboarding, profile, CV, autopilot, openings, qualification, companies, applications, interviews, forms, sources, discovery, analytics, exports, settings, admin, learning, mobile assistant, mobile admin.
- Verification ciblee de l'import CV: l'onglet import contient un input fichier et un textarea, mais pas de drag and drop.
- Mesure composer chat: 5 lignes saisies donnent `scrollHeight=121` pour `clientHeight=42`, donc pas d'auto-resize visible.
- Parcours isole avec base neuve sur `http://127.0.0.1:8421`, root `.tmp/uiux-real-user-root`.
- Import UI de trois CV PDF reels issus du dataset local: Data Science, Operations Manager, Accountant. Les trois echouent avec `CV file conversion produced no text.`
- Fallback UI par collage de trois CV textes realistes: Data Engineer, Operations Manager, Accountant. Les trois echouent a l'extraction avec `Erreur HTTP 500`.
- Diagnostic serveur associe a l'extraction CV: Ollama renvoie `HTTP Error 404: Not Found`; l'UI ne l'explique pas.
- Parcours UI de recherche: creation d'une source RemoteOK, dry-run, scan reel, consultation des offres. Aucune offre produite, aucun resultat de scan persistant visible.
- Parcours UI auto-pilote: clic sur `Scanner` en mode simulation recommande. Aucun run ni resultat visible, opportunites a 0.

## Limites

Audit sans correction produit.

Le test initial avec captures Playwright a contribue au crash machine signale. La reprise a d'abord utilise une collecte visuelle plus legere, puis une seconde passe de parcours reels avec une base isolee.

Les parcours reels ont ete executes via navigateur automatise pour cliquer, saisir et uploader dans l'UI, afin de rester reproductible. Les actions produit elles-memes correspondent aux actions d'un utilisateur humain: choisir un CV, cliquer, coller un texte, creer une source, lancer un scan, consulter les pages.

Aucune correction de code n'a ete faite et aucun `python dev.py validate` n'a ete lance, conformement a la demande explicite de ne pas lancer une validation longue pour une modification documentaire.

Le depot etait deja sur `feature/fastjob-frontend`, pas sur `dev`, avec beaucoup d'untracked preexistants. Aucun commit ni push n'a ete effectue dans cet audit.
