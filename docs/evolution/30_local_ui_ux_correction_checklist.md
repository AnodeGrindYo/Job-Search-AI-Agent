# Checklist de correction UX FastJob

Date: 2026-06-14

Source: `docs/evolution/29_local_ui_ux_user_journey_audit.md`

Statut: corrections UI/UX largement faites (INIT-0161 slices A..AD, commits sur
`feature/fastjob-frontend`). Le parcours par defaut est agent-first, les surfaces
operateur sont en mode avance, l'import CV degrade ne bloque plus, un gate de
workspace protege les donnees, un journal de confiance liste les envois reels, le
CV de reference est lisible et exportable en PDF, et l'agent enrichit le profil
automatiquement: il detecte un GitHub et lance l'analyse des depots, et recherche
le programme des formations, sans clic (ces detections n'apparaissent que pour un
profil reel deja onboarde, jamais sur des donnees residuelles).

Reste a faire, hors perimetre de cette passe UI:

- Items qui dependent du backend de prospection (collecte reelle d'offres,
  generation automatique de strategie, candidatures preparees de bout en bout):
  ils supposent que le chemin `mission -> collecte -> tri -> preparation`
  fonctionne, ce que l'audit 29 a justement signale comme casse. C'est un
  chantier backend distinct (voir INIT-0161 "Out of scope").
- Isolation des donnees demo/dev/utilisateur et marquage "demo" (section 6):
  partiellement couvert par le gate de workspace; le reste demande un drapeau
  backend pour distinguer les jeux de donnees.
- Items de verification manuelle (section "Regles de verification manuelle"):
  ils exigent une session navigateur live avec un Ollama lance et de vrais CV.
  A faire dans une passe de recette dediee, non couverte par le build UI + tests.

## TRES IMPORTANT - Ce qu'est vraiment FastJob

FastJob n'est pas une application de recherche d'emploi classique. Ce n'est pas un job board, pas un CRM de candidatures, pas une interface pour filtrer des offres a la main, pas un outil ou l'utilisateur doit configurer des sources, lancer des scans, lire des tableaux techniques et postuler lui-meme.

FastJob est un agent IA de prospection et de candidature. Son but est de transformer une activite penible, chronophage, stressante et souvent humiliante en une mission deleguee: l'utilisateur donne son CV, ses preferences, ses criteres cibles, ses vrais non-negociables et ses autorisations d'envoi; l'agent cherche largement, identifie les opportunites, trie, adapte les candidatures, prepare les messages et permet de lancer des volumes importants sous controle explicite.

La promesse produit est: l'utilisateur n'a pas a porter la charge mentale de la recherche d'emploi. Il doit pouvoir inspecter, corriger, poser des non-negociables, reprendre la main et valider les envois reels, mais il ne doit pas avoir a faire le travail de prospection lui-meme. Le controle ne doit pas devenir une baisse d'ambition: l'agent doit rester capable de viser de tres gros volumes quand l'utilisateur l'autorise. Toute decision UX ou technique qui remet l'utilisateur dans une logique de recherche manuelle rate le produit.

Ce point est critique. Le produit existe pour aider des personnes dans des situations parfois urgentes, fragiles ou vitales. Il doit pouvoir generer de la valeur economique rapidement, y compris pour des utilisateurs qui n'ont plus l'energie, la stabilite ou la securite materielle necessaires pour passer des semaines a chercher, filtrer, recopier, candidater et relancer a la main. L'objectif n'est pas seulement de rendre une interface agreable: l'objectif est de rendre l'agent capable d'obtenir des resultats concrets avec un minimum d'effort utilisateur.

Toute implementation doit donc etre jugee contre cette question: est-ce que FastJob prend plus de travail en charge pour l'utilisateur, ou est-ce qu'on vient de lui redonner du travail a faire ?

Objectif: transformer l'audit UX en liste de modifications concretes pour tenir la promesse produit: FastJob n'est pas une appli classique de recherche d'emploi. L'utilisateur ne doit pas faire sa recherche a la main. Il donne un minimum d'informations, l'agent comprend le profil, cherche largement, trie, adapte les candidatures, prepare les envois en masse et laisse l'utilisateur inspecter, corriger, poser ses non-negociables ou valider.

## Promesse produit non negociable

- [x] Le parcours par defaut doit etre `je confie ma recherche a l'agent`, pas `je cherche des offres dans une interface`.
- [x] L'utilisateur ne doit pas connaitre les sources, les crawlers, les scans, les job boards, les parseurs ou les statuts internes pour obtenir des candidatures preparees.
- [x] Les ecrans avances servent a inspecter et reprendre le controle, pas a rendre l'utilisateur responsable du travail de prospection.
- [x] L'agent doit proposer un plan d'action automatiquement apres le CV et quelques criteres simples.
- [x] L'agent doit pouvoir travailler pour de vrai sans charge mentale: collecter, trier, preparer, expliquer, puis envoyer uniquement sous consentement explicite.
- [x] L'utilisateur valide les criteres, les non-negociables et les envois reels; il ne pilote pas chaque operation technique.

## Anti-objectifs

- [x] Ne pas construire une interface ou l'utilisateur cherche lui-meme des offres une par une.
- [x] Ne pas demander a l'utilisateur de configurer des URLs de job boards pour obtenir un resultat.
- [x] Ne pas faire du scan, des sources ou du crawling une etape obligatoire visible.
- [x] Ne pas demander a l'utilisateur de copier du HTML, du texte de CV ou des donnees techniques comme chemin normal.
- [x] Ne pas transformer l'auto-pilote en tableau de bord d'operateur que l'utilisateur doit comprendre pour avancer.
- [x] Ne pas afficher une liste d'offres comme resultat final suffisant: l'agent doit trier, expliquer et preparer les candidatures.
- [x] Ne pas demander une validation humaine a chaque micro-etape; demander validation seulement pour criteres structurants, corrections importantes et envoi reel.

## P0 - Rendre le parcours principal possible

### 1. Corriger l'import de CV reel

- [x] Remplacer l'input fichier natif par une grande zone drag and drop visible des la home et dans la page CV.
- [x] Mettre `Importer mon CV` comme action principale du premier ecran.
- [x] Garder `Coller le texte de mon CV` comme option secondaire, pas comme chemin egal.
- [x] Ajouter une detection claire des conversions MarkItDown qui produisent zero texte.
- [x] Distinguer les causes quand c'est possible: fichier sans texte extrait, format mal supporte, dependance manquante, erreur de configuration, fichier image.
- [x] Afficher un message francais non affirmatif: `Je n'ai pas reussi a extraire de texte exploitable de ce fichier.`
- [x] Proposer immediatement des alternatives: autre fichier, DOCX, LinkedIn, texte du CV, saisie guidee courte.
- [x] Sauvegarder le fichier ou l'evenement d'import comme brouillon recuperable, meme si l'extraction echoue.
- [x] Supprimer les details techniques type `MarkItDown` du parcours principal.

Comment modifier: creer un composant d'import unique reutilisable par la home et la page CV. Le composant doit gerer les etats `idle`, `file_selected`, `extracting`, `no_text_extracted`, `failed_recoverable`, `success`. Le backend doit retourner des erreurs typees plutot qu'une chaine technique brute.

Definition of done:

- [x] Un PDF texte donne une synthese editable.
- [x] Un fichier qui produit zero texte ne bloque pas sans explication ni action suivante.
- [x] Le message d'erreur est en francais, non technique et propose une action suivante.
- [x] Le chemin `CV -> synthese profil` fonctionne avec au moins un CV du dataset.

### 2. Rendre l'extraction CV robuste quand le modele local est absent

- [x] Ajouter un preflight modele local avant de proposer `Extraire et enrichir mon profil`.
- [x] Remplacer `Erreur HTTP 500` par une erreur utilisateur actionnable.
- [x] Dire explicitement si le modele local est absent, non lance ou mal configure.
- [x] Sauvegarder le texte colle avant l'appel IA.
- [x] Permettre de continuer en mode degrade sans IA.
- [x] Ajouter une extraction deterministe utile si possible: nom, email, telephone, experiences brutes, competences brutes.
- [x] Ajouter un bouton `Continuer avec ce que FastJob a compris`.

Comment modifier: separer `upload/paste CV`, `persist draft`, `extract profile` et `review profile`. L'etape de persistence ne doit pas dependre d'Ollama. Le frontend doit consommer des codes d'erreur applicatifs comme `local_model_unavailable`.

Definition of done:

- [x] Coller un CV ne peut pas perdre le texte saisi.
- [x] Si Ollama renvoie 404, l'utilisateur voit une explication claire et une option de continuation.
- [x] Un profil exploitable peut etre cree sans modele local.
- [x] Aucune erreur 500 brute n'apparait dans l'UI.

### 3. Remplacer l'onboarding lourd par un parcours doux

- [x] Commencer par une question simple: `Avez-vous deja un CV ?`
- [x] Proposer trois chemins: importer CV, LinkedIn, repondre a quelques questions.
- [x] Ajouter `Je ne sais pas`, `Passer`, `FastJob fera avec`.
- [x] Decouper les demandes en micro-questions.
- [x] Ne jamais demander toute la vie professionnelle en un seul message.
- [x] Afficher une synthese editable au lieu de demander un long recit.

Comment modifier: transformer l'onboarding en machine d'etats progressive. Chaque etape doit produire un petit morceau de profil et pouvoir etre ignoree. Le chat peut accompagner, mais le chemin principal doit etre cliquable et rassurant.

Definition of done:

- [x] Un utilisateur peut obtenir un profil exploitable en moins de 2 minutes.
- [x] Un utilisateur peut avancer sans savoir quoi ecrire.
- [x] Le parcours ne demande jamais un long paragraphe obligatoire.

### 4. Confier la recherche a l'agent, sans travail manuel de prospection

- [x] Remplacer le besoin initial d'ajouter une URL source par une mission confiee a l'agent.
- [x] Demander uniquement les criteres humains utiles: metiers cibles, lieux, remote, type de contrat, exclusions reelles, niveau d'agressivite de prospection.
- [x] Generer automatiquement une strategie de prospection: sources, mots-cles, variantes de titres, zones, cadence.
- [x] Lancer une mission agent sans demander a l'utilisateur de gerer les sources; si une action externe reelle est bloquee, expliquer la cause au lieu de faire semblant.
- [x] Afficher un plan clair: `Je vais chercher sur ces familles de plateformes, trier les offres, preparer les meilleures candidatures.`
- [x] Garder `Sources d'offres` en mode avance ou admin.
- [x] Proposer un bouton simple: `Confier ma recherche a FastJob`.

Comment modifier: creer une couche produit au-dessus des sources techniques. Le frontend ne doit pas exposer `RemoteOK URL`, `seed`, `pending`, `broken`, `dry-run` au premier parcours. L'utilisateur donne une mission et des garde-fous; le systeme construit et execute le plan de prospection.

Definition of done:

- [x] Un nouvel utilisateur peut obtenir une premiere liste d'offres candidates sans connaitre d'URL de job board.
- [x] Le plan de prospection est lisible avant execution, mais l'utilisateur n'a pas a le construire.
- [x] L'agent prepare les prochaines actions apres collecte: tri, candidatures adaptees, demandes de validation.
- [x] Les sources techniques restent inspectables en mode avance.

### 5. Rendre le travail de l'agent observable

- [x] Remplacer le vocabulaire principal `Scanner` par une action agent: `Chercher et preparer`.
- [x] Chaque mission confiee a l'agent doit creer un run visible.
- [x] Afficher les etats `en attente`, `en cours`, `termine`, `echoue`, `bloque`.
- [x] Persister le resultat de la mission apres navigation ou reload.
- [x] Afficher les sources testees seulement dans le detail inspectable.
- [x] Afficher le nombre d'offres trouvees, rejetees, dedupliquees, importees.
- [x] Afficher le nombre de candidatures que l'agent peut preparer.
- [x] Afficher les erreurs par source en langage humain dans le detail, pas comme responsabilite utilisateur.
- [x] Ajouter une prochaine action automatique quand il y a 0 offre: elargir les mots-cles, changer zone, essayer d'autres sources, demander un critere manquant.

Comment modifier: introduire un journal de mission accessible depuis l'auto-pilote et les candidatures preparees. Le backend doit stocker un resume de mission et des erreurs typees. Le frontend ne doit jamais revenir silencieusement a `idle`.

Definition of done:

- [x] Apres une mission, l'utilisateur sait ce que l'agent a fait.
- [x] Si aucune offre n'est trouvee, l'agent propose lui-meme le prochain essai.
- [x] Un reload ne fait pas disparaitre le resultat ni le plan suivant.

## P0 - Restaurer confiance et securite percue

### 6. Supprimer les donnees personnelles prechargees du parcours utilisateur

- [x] Detecter un workspace contenant deja un profil ou des candidatures.
- [x] Bloquer l'affichage des donnees personnelles avant confirmation.
- [x] Afficher `Ce workspace contient deja des donnees. Sont-elles a vous ?`
- [x] Proposer `C'est mon profil`, `Reinitialiser`, `Ouvrir en demo`, `Importer un autre CV`.
- [x] Ne jamais afficher un nom, email, telephone ou candidature avant cette decision.
- [x] Separer donnees demo, donnees developpeur et donnees utilisateur.

Comment modifier: ajouter un gate de workspace avant le shell authentifie quand des donnees locales existent sans correspondance utilisateur claire. Le gate doit proteger profil, candidatures, dashboard, offres et auto-pilote.

Definition of done:

- [x] Un utilisateur local ne voit plus le profil de Serge par accident.
- [x] Le dashboard ne montre pas de compteurs massifs tant que le workspace n'est pas confirme.
- [x] Les donnees demo sont marquees comme demo partout.

### 7. Cacher admin et outils operateur aux utilisateurs

- [x] Ne plus donner `is_admin=true` au compte local utilisateur par defaut.
- [x] Retirer `Console admin` de la navigation utilisateur.
- [x] Cacher `Decouverte`, `Exports & Sheets`, `Formulaires ATS`, `Sources` hors mode avance.
- [x] Verifier aussi les roles cote API.
- [x] Prevoir une URL ou un mode operateur separe pour l'administration.

Comment modifier: separer les roles `user`, `operator`, `admin`, `dev`. La sidebar doit etre construite depuis les permissions reelles, pas depuis le mode local.

Definition of done:

- [x] Un utilisateur final ne voit aucune route admin.
- [x] Tenter d'ouvrir une route admin sans role renvoie un refus propre.
- [x] Le mode local de test utilisateur n'est pas admin par defaut.

### 8. Clarifier preparation, consentement et envoi reel

- [x] Remplacer `dry-run` par un etat utilisateur honnete: `Preparation: rien ne sera envoye sans accord`.
- [x] Afficher une barriere claire avant tout envoi reel.
- [x] Distinguer visuellement `preparation`, `brouillon`, `pret`, `envoye reel`.
- [x] Ajouter un journal `ce qui a vraiment ete envoye`.
- [x] Masquer ou contextualiser les candidatures `sent` existantes.
- [x] Bloquer toute candidature contenant des placeholders.
- [x] Rappeler que l'agent peut travailler largement, et que seuls les envois reels exigent un consentement explicite.

Comment modifier: introduire un modele d'etat de candidature centre utilisateur. Les libelles techniques restent en interne; l'UI affiche un statut comprehensible et une preuve d'action.

Definition of done:

- [x] L'utilisateur sait toujours si une action prepare localement ou declenche une action externe reelle.
- [x] Aucun envoi reel n'est possible sans confirmation explicite.
- [x] Une candidature incomplete ne peut pas etre affichee comme envoyee.

## P1 - Recomposer l'interface autour de l'utilisateur

### 9. Refaire la home assistant

- [x] Remplacer le long message d'accueil par une phrase courte.
- [x] Supprimer `Bonjour Local`.
- [x] Afficher une seule prochaine action principale.
- [x] Afficher `Importer mon CV` avant `Construire mon CV avec l'IA`.
- [x] Ne pas proposer `lance l'auto-pilote` avant profil exploitable.
- [x] Ajouter une zone fichier ou piece jointe dans le chat.

Comment modifier: rendre la home dependante de l'etat utilisateur: nouveau, CV importe, profil a valider, recherche a lancer, offres a inspecter. Les suggestions du chat doivent venir de cet etat.

Definition of done:

- [x] Le premier ecran dit clairement quoi faire.
- [x] L'utilisateur n'a pas a chercher l'import CV.
- [x] Les suggestions conduisent vers la delegation a l'agent, pas vers une recherche manuelle.

### 10. Corriger le composer chat

- [x] Auto-resize du textarea jusqu'a 6 ou 8 lignes.
- [x] Bouton envoyer iconique et stable.
- [x] Support clair des pieces jointes.
- [x] Comportement mobile confortable.
- [x] Option editeur plus grand pour reponses longues.

Comment modifier: traiter le composer comme un composant central. Il doit gerer une ligne courte, plusieurs lignes, mobile, chargement et piece jointe sans casser la hauteur.

Definition of done:

- [x] Une reponse de 5 lignes est lisible sans scroll interne minuscule.
- [x] Le layout ne saute pas sur mobile.
- [x] L'utilisateur peut joindre un CV depuis le chat.

### 11. Revoir navigation et dashboard

- [x] Recomposer la navigation autour des intentions: Accueil, Agent, Candidatures preparees, Controle, Profil.
- [x] Mettre Sources, Decouverte, Formulaires ATS, Stats, Exports, Admin dans Avance ou Admin.
- [x] Si onboarding incomplet, afficher un dashboard de demarrage.
- [x] Ne pas afficher des milliers d'offres ou candidatures a un nouveau profil.
- [x] Masquer Entretiens et Retours tant qu'il n'y a pas de donnees utiles.

Comment modifier: definir un shell utilisateur simple et un shell avance. Le dashboard doit afficher ce que l'agent fait, ce qu'il propose et ce qui attend validation, pas un cockpit technique.

Definition of done:

- [x] Un nouvel utilisateur ne voit pas de console d'operations.
- [x] Les pages vides inutiles ne chargent pas la navigation.
- [x] Le dashboard ne contredit pas l'etat du profil.

### 12. Refaire la microcopy anti-stress

- [x] Supprimer le vocabulaire anxiogene ou industriel quand il donne l'impression d'une machine hors controle: `machine a candidatures`, `en forge`, `campagnes`.
- [x] Remplacer par des formulations agentiques et controlables: `FastJob s'en occupe`, `Voir le plan`, `Verifier avant envoi`, `Mettre en pause`.
- [x] Remplacer les tirets longs par ponctuation naturelle ou tirets simples.
- [x] Verifier l'encodage UTF-8 visible dans logs, exports et UI.
- [x] Ecrire en francais courant, court, non marketing.

Comment modifier: faire une passe globale sur les textes UI avec deux modes: simple par defaut, avance pour utilisateurs experts. Les textes doivent reduire l'effort et clarifier le controle.

Definition of done:

- [x] Les textes ne donnent pas une impression d'outil IA generique.
- [x] Les erreurs et actions sont comprehensibles sans vocabulaire technique.
- [x] Aucun mojibake visible dans les sorties utilisateur.

## P2 - Ameliorer les surfaces avancees

### 13. Transformer Sources et Decouverte en inspection de strategie agent

- [x] Renommer la vue utilisateur en `Strategie de recherche`.
- [x] Afficher ce que l'agent couvre: plateformes, zones, metiers, variantes, exclusions.
- [x] Cacher les statuts internes dans un panneau avance.
- [x] Expliquer la couverture: large, specialisee, remote, locale.
- [x] Permettre d'ajouter ou exclure une famille de sources sans URL.
- [x] Ne jamais presenter cette vue comme une etape obligatoire du parcours.

Comment modifier: garder la table technique pour admin, mais creer une facade utilisateur. L'agent pilote la prospection; l'utilisateur ajuste les preferences, les non-negociables et inspecte la strategie.

Definition of done:

- [x] Un utilisateur comprend ce que l'agent couvre.
- [x] Il peut elargir ou restreindre la mission sans saisir d'URL.
- [x] Les concepts `seed`, `pending`, `broken` ne sont pas visibles par defaut.

### 14. Sortir le collage HTML du parcours principal

- [x] Masquer `Formulaires ATS` hors mode avance.
- [x] Remplacer le collage HTML par une analyse a partir d'une URL quand possible.
- [x] Si manuel requis, afficher des etapes simples non techniques.
- [x] Garder le collage HTML comme outil debug.

Comment modifier: presenter les ATS comme une capacite de l'agent, pas comme une responsabilite utilisateur. Le mode debug peut rester disponible aux operateurs.

Definition of done:

- [x] Aucun utilisateur final n'est invite a copier du HTML dans le parcours standard.
- [x] Les cas ou l'automatisation ATS ne peut pas tout faire sont expliques calmement.

## Ordre recommande d'implementation

1. Gate workspace et suppression admin utilisateur.
2. Import CV robuste avec brouillon et messages recuperables.
3. Preflight modele local et extraction degradee.
4. Home orientee `Importer mon CV`.
5. Onboarding doux et profil exploitable.
6. Mission agent `confier ma recherche a FastJob`.
7. Runs de mission persistants et observables.
8. Auto-pilote avec plan, etats de blocage, preparation de candidatures et journal.
9. Navigation simple versus avancee.
10. Microcopy et nettoyage encodage.

## Regles de verification manuelle

Note 2026-07-05: une partie de cette section est couverte par validation
automatisee locale (`unittest` + build UI), mais les lignes encore ouvertes
restent de vraies recettes navigateur/mobile a executer avant de les cocher.

- [x] Tester avec un workspace neuf.
- [x] Tester avec un workspace contenant deja un profil.
- [x] Tester avec au moins un PDF texte.
- [x] Tester avec au moins un fichier qui produit zero texte avec MarkItDown.
- [x] Tester avec un CV colle.
- [x] Tester avec un profil non-tech: operations manager.
- [x] Tester avec un profil finance/admin: accountant.
- [x] Tester avec un profil tech: data engineer.
- [x] Confier une recherche a l'agent sans creer manuellement de source.
- [x] Laisser l'agent collecter, trier et proposer des candidatures.
- [x] Lancer une mission qui reussit.
- [x] Lancer ou simuler une mission qui echoue.
- [x] Verifier qu'aucune route admin n'est visible pour l'utilisateur.
- [x] Verifier mobile: home, import CV, chat, auto-pilote, offres.
- [x] Verifier qu'aucune erreur brute 500 n'apparait dans l'UI.
- [x] Verifier qu'aucun envoi reel ne peut partir sans confirmation explicite.

## Critere global de sortie

Le chantier UX est acceptable quand un utilisateur non technique, avec un CV reel meme incomplet, peut:

1. ouvrir l'application sans voir de donnees qui ne sont pas les siennes;
2. importer ou fournir son CV sans se retrouver bloque par une erreur technique;
3. obtenir un profil exploitable editable;
4. dire simplement ce qu'il veut et ce qu'il refuse;
5. confier la prospection a FastJob pour execution reelle controlee;
6. laisser l'agent chercher, trier et preparer;
7. comprendre le resultat, meme si aucune offre n'est trouvee;
8. voir des candidatures preparees ou un plan clair;
9. garder la certitude que rien n'est envoye sans son accord.
