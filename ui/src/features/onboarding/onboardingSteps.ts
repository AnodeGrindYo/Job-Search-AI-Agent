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
      "Quelques mots suffisent. Vous pourrez completer plus tard; FastJob commence avec ce qu'il a.",
    fields: [
      {
        id: "parcours",
        label: "Ce que vous avez deja fait",
        placeholder:
          "Ex. : support client, comptabilite, gestion d'equipe, developpement, logistique...",
      },
      {
        id: "formation",
        label: "Formation ou certifications, si utile",
        placeholder: "Ex. : BTS, master, certification, formation courte, autodidacte...",
      },
    ],
  },
  {
    step: 2,
    title: "Ce que vous savez faire",
    description:
      "Listez seulement ce qui vous vient. L'agent structurera et completera depuis le CV.",
    fields: [
      {
        id: "competences",
        label: "Competences principales",
        placeholder: "Ex. : Excel, relation client, Python, paie, gestion de projet...",
      },
      {
        id: "outils",
        label: "Outils ou environnements",
        placeholder: "Ex. : Sage, SAP, Git, Jira, Figma, Linux, Google Sheets...",
      },
    ],
  },
  {
    step: 3,
    title: "Ce que vous voulez",
    description:
      "Donnez la direction. FastJob transformera ca en strategie de prospection large.",
    fields: [
      {
        id: "postes",
        label: "Postes ou types de postes vises",
        placeholder: "Ex. : assistant comptable, operations manager, data engineer...",
      },
      {
        id: "geographie",
        label: "Zone et teletravail",
        placeholder: "Ex. : Toulouse, Lyon, France remote, hybride accepte...",
      },
      {
        id: "salaire",
        label: "Salaire ou rythme, si vous avez une idee",
        placeholder: "Ex. : au moins 35 k brut, temps plein, freelance possible...",
      },
    ],
  },
  {
    step: 4,
    title: "Preferences et non-negociables",
    description:
      "Ce qui aide l'agent a candidater mieux, sans vous redonner le travail.",
    fields: [
      {
        id: "motivation",
        label: "Ce qui vous convient le mieux",
        placeholder: "Ex. : equipe stable, horaires previsibles, autonomie, impact...",
      },
      {
        id: "secteurs",
        label: "A privilegier ou eviter",
        placeholder: "Ex. : eviter defense, privilegier sante, eviter astreintes...",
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
    title: "Dernieres consignes",
    description:
      "Facultatif. Ajoutez seulement ce que l'agent doit absolument savoir.",
    fields: [
      {
        id: "relecture",
        label: "A mettre en avant ou eviter",
        placeholder:
          "Ex. : insister sur l'experience client, eviter les deplacements longs...",
      },
    ],
  },
];
