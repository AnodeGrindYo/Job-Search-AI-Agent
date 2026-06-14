# FastJob — Rapport d'usage tokens & modèle économique (mesure initiale)

> But : disposer de **données réelles de consommation de tokens** pour concevoir
> le modèle économique et le présenter à des financeurs. Toutes les mesures
> ci-dessous sont issues du harness `scripts/usage_harness.py` exécuté sur la
> machine locale, avec le **vrai** modèle Ollama, et enregistrées dans le ledger
> `llm_usage` sous des comptes **synthétiques** (`account_kind = 'synthetic'`)
> pour ne pas polluer les futures mesures des testeurs humains.

## 1. Comment c'est instrumenté

- **Ledger `llm_usage`** : une ligne par appel modèle (utilisateur, modèle,
  tokens d'entrée/sortie, total, `is_synthetic`, horodatage). Alimenté par un
  **observateur découplé** : `ollama_client` émet les compteurs renvoyés par
  Ollama (`prompt_eval_count` / `eval_count`), `app.usage.recorder` les persiste.
  La couche LLM ne dépend pas de la base.
- **Attribution par utilisateur** : une `ContextVar` posée par la dépendance
  d'auth relie chaque appel au bon compte.
- **Distinction tests / humains** : `users.account_kind` ∈
  `{tester (humain beta), synthetic (harness automatisé), operator (interne)}`.
  Reporté sur chaque ligne d'usage → l'admin filtre `all / human / synthetic`.
- **Console admin** : `GET /api/v1/admin/usage/{summary,events,pricing}` +
  l'onglet « Usage & coûts » (totaux, par utilisateur, par modèle, coût estimé,
  coût moyen / utilisateur, bascule humain ⇆ synthétique).

> ⚠️ L'inférence est **locale** (Ollama) : il n'y a pas de facture au token. Les
> coûts sont une **estimation** du coût hébergé équivalent (carte de tarifs
> configurable dans `app/usage/pricing.py`), utile pour raisonner le pricing —
> pas une dépense réelle. Le coût réel est l'amortissement GPU + électricité,
> dominé par le **débit/concurrence**, pas par le token.

## 2. Mesure réelle (N = 4 parcours d'extraction de CV)

Modèle : `qwen3.6:35b-a3b` (MoE, ~3 B paramètres actifs). Étape mesurée :
extraction structurée d'un CV (`cv_importer`), une des briques du parcours.

| Parcours | Tokens entrée | Tokens sortie | Total |
|---|---|---|---|
| 1 | 1 115 | 2 981 | 4 096 |
| 2 | 1 463 | 2 633 | 4 096 |
| 3 | 1 109 | 2 950 | 4 059 |
| 4 | 505 | 3 591 | 4 096 |
| **Total** | **4 192** | **12 155** | **16 347** |

- **≈ 4 087 tokens / appel** d'extraction, dont **~74 % en sortie**.
- Coût estimé (tarif planning 0,20 $ / 0,60 $ par M tokens entrée/sortie) :
  **≈ 0,00203 $ / appel**, soit **0,0081 $ pour les 4 parcours**.
- Note : la sortie est plafonnée autour de ~4 096 (contexte du modèle) car le
  prompt d'extraction a fait « bavarder » le modèle ; en production le prompt est
  plus serré. C'est donc une **borne haute** par appel.

Reproductible à plus grande échelle :
```
PYTHONPATH=src python scripts/usage_harness.py --count 20 --model qwen3.6:35b-a3b
```

## 3. Extrapolation : coût d'un parcours complet

Un parcours candidat enchaîne plusieurs appels LLM (onboarding reformulé en 5
étapes, extraction CV, analyse d'entreprise, **rédaction des lettres/emails de
motivation**, relances). À ~4 k tokens/appel et ~0,002 $/appel :

| Poste | Volume typique | Coût estimé |
|---|---|---|
| Onboarding (5 étapes) + extraction CV | one-time, ~6 appels | ~0,012 $ |
| Analyse d'entreprise | ~1 / entreprise ciblée | ~0,002 $ / entreprise |
| **Lettres + emails de motivation** | **1 / candidature** | **~0,002 $ / candidature** |
| Relances | ~1 / relance | ~0,002 $ / relance |

**Le pilote automatique est le moteur de coût** — et c'est précisément l'argument
produit : des **centaines** de candidatures, chacune rédigée individuellement.

| Profil d'usage | Candidatures | Coût inférence estimé / mois |
|---|---|---|
| Découverte | 20 | ~0,05 $ |
| Actif | 200 | ~0,45 $ |
| Intensif | 500 | ~1,10 $ |
| Industriel | 700+ | ~1,60 $ + |

Même au volume « industriel » promis (500–700+ candidatures optimisées), le coût
d'inférence **équivalent hébergé** par utilisateur reste de l'ordre de **1–2 $/mois**
— et le coût **réel** (local) est encore plus bas. C'est le cœur de la thèse
d'investissement : **automatisation à volume massif à coût marginal quasi nul**.

## 4. Implications pour le modèle économique

1. **La marge n'est pas contrainte par le token.** Un abonnement même modeste
   (p. ex. 9–19 €/mois) couvre des centaines de candidatures avec une marge
   brute très élevée. La vraie contrainte est le **débit GPU / la concurrence**
   (cf. `infra/topology` : `max_concurrent_workflows`, `max_concurrent_crawls`).
2. **Tarification recommandée : par volume de candidatures**, pas par token —
   c'est lisible pour l'utilisateur et aligné sur la valeur (un emploi décroché).
   Ex. paliers : Gratuit 20/mois · Pro 300/mois · Power 1000/mois.
3. **Mesure continue** : le ledger permet de suivre le coût réel par cohorte et
   d'ajuster les paliers. Les comptes `synthetic` sont exclus des analyses
   commerciales d'un clic (scope « testeurs humains »).
4. **Prochaine donnée à capturer** : le coût d'un *cycle auto-pilote complet*
   (lettres en lot) sur des comptes synthétiques, pour chiffrer précisément le
   coût au « lot de 100 candidatures ».

## 5. Distinguer tests automatisés et testeurs humains

- Comptes synthétiques créés par le harness : `account_kind = 'synthetic'`.
- Testeurs beta humains : comptes normaux (`tester`) créés via la console admin.
- Chaque ligne `llm_usage` porte `is_synthetic` ; la console admin et l'API
  `?scope=human|synthetic|all` séparent les deux. Les chiffres commerciaux se
  lisent donc **hors trafic de test**.

---

*Mesure initiale (N=4) — méthodologie et outillage en place pour produire des
chiffres à plus grande échelle à la demande.*
