/** Definition of the 5 onboarding wizard steps (mirrors onboarding_reformulator). */

export interface StepField {
  id: string;
  label: string;
  placeholder: string;
}

export interface StepDef {
  step: number;
  title: string;
  description: string;
  fields: StepField[];
}

export const ONBOARDING_STEPS: StepDef[] = [
  {
    step: 1,
    title: "Votre parcours",
    description:
      "Racontez votre parcours avec vos mots. L'IA locale le transforme en profil structuré, sans rien inventer.",
    fields: [
      {
        id: "parcours",
        label: "Décrivez votre parcours professionnel",
        placeholder:
          "Ex. : 6 ans d'expérience en développement, d'abord chez X puis Y, où je travaillais sur…",
      },
      {
        id: "formation",
        label: "Votre formation et vos diplômes",
        placeholder: "Ex. : Master informatique à l'université de…, obtenu en…",
      },
    ],
  },
  {
    step: 2,
    title: "Vos compétences",
    description:
      "Listez tout ce que vous savez faire : langages, outils, méthodes, savoir-faire métier.",
    fields: [
      {
        id: "competences",
        label: "Vos compétences principales",
        placeholder: "Ex. : Python, SQL, gestion de projet, Docker…",
      },
      {
        id: "outils",
        label: "Outils et environnements que vous maîtrisez",
        placeholder: "Ex. : Git, Linux, Jira, Figma…",
      },
    ],
  },
  {
    step: 3,
    title: "Votre recherche",
    description:
      "Quels postes visez-vous, où, en remote ou sur site, et pour quel salaire ?",
    fields: [
      {
        id: "postes",
        label: "Les postes que vous visez",
        placeholder: "Ex. : développeur backend, data engineer…",
      },
      {
        id: "geographie",
        label: "Zones géographiques et télétravail",
        placeholder: "Ex. : Toulouse et alentours, full remote accepté partout…",
      },
      {
        id: "salaire",
        label: "Vos attentes salariales",
        placeholder: "Ex. : entre 40 et 50 k€ brut annuel",
      },
    ],
  },
  {
    step: 4,
    title: "Vos préférences",
    description:
      "Ce qui vous motive, les secteurs à privilégier ou à éviter, vos liens utiles.",
    fields: [
      {
        id: "motivation",
        label: "Ce qui vous motive dans votre prochain poste",
        placeholder: "Ex. : des projets à impact, une équipe expérimentée…",
      },
      {
        id: "secteurs",
        label: "Secteurs ou entreprises à éviter / privilégier",
        placeholder: "Ex. : éviter la défense, privilégier la santé…",
      },
      {
        id: "liens",
        label: "Portfolio, site personnel, LinkedIn",
        placeholder: "Ex. : https://monportfolio.dev",
      },
    ],
  },
  {
    step: 5,
    title: "Relecture finale",
    description:
      "Un dernier regard : précisez ce que vous voulez corriger ou mettre en avant.",
    fields: [
      {
        id: "relecture",
        label: "Remarques finales sur votre profil",
        placeholder:
          "Ex. : insister sur mon expérience cloud, corriger l'intitulé du dernier poste…",
      },
    ],
  },
];
