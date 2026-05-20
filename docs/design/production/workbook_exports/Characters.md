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
