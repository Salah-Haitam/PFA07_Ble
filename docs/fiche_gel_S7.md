# Fiche de gel S7 : documents à signer pour clore S7

**Établie le 4 décembre 2026** (recommandation 1 de l'expertise S7 : « avenant signé et daté ; registre des décisions et règles de modification du protocole »).

Chaque signature porte sur **une version exacte** du document, identifiée par son empreinte SHA-256 (fins de ligne ramenées à LF). Pour vérifier qu'aucun document n'a changé depuis la signature :

```
python verifier_gel.py
```

## 1. Documents gelés

| Réf. | Document | SHA-256 | Qui signe |
|---|---|---|---|
| D01 | `docs/avenant_R1_changement_culture.md` | `535fd3d521ce5004cf19e53d1c8c175406232893fef16f1ee89031f59eadbf3e` | équipe **et encadrant** |
| D06 | `docs/fiche_inspection_R5.md` | `450c13b39400df5cb05f8e09aafab75f46439a2d891396b3d72c95892e9101af` | équipe |
| D09 | `docs/decision_R4_independance.md` | `3387fb280cfd2107852f467c8b9a0192d143590edc1cf61d0aca08f94e8ce158` | équipe **et encadrant** |
| D13 | `docs/protocole_S7.md` | `be64de9e0ede8afa48696aaa18173154fc60105a0b38619c61e8d0b9a15910e6` | équipe |
| D19 | `docs/methode_R3_inspection.md` (version du 05/12/2026) | `78be2692783ab2363d8125707792a7be7211c76d473d8867f2b71a4f8d442087` | équipe |
| REG | `docs/registre_decisions.md` (version du 05/12/2026) | `97188a50912247be9626f21f94691188088e972e8239c09b516fa3dce6406aec` | équipe **et encadrant** |

## 2. Signatures de l'équipe

En signant, chaque membre atteste avoir relu les six documents ci-dessus dans la version identifiée par leur empreinte, et en approuver le contenu.

| Membre | D01 | D06 | D09 | D13 | D19 | REG | Date | Signature |
|---|---|---|---|---|---|---|---|---|
| IKTACHE Chouaib | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | | |
| ZAKI Rim | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | | |
| HAITAM Salah-Eddine | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | | |

## 3. Approbation de l'encadrant

| Document | Décision (approuvé / approuvé avec réserves / refusé) | Réserves éventuelles | Date | Signature |
|---|---|---|---|---|
| D01 Avenant : changement de culture tomate → blé | | | | |
| D09 Partition principale par séance photo (60 s) | | | | |
| REG Registre des décisions et règles de modification | | | | |

Pr. Mohammed MESTARI

## 4. Procédure

1. Vérifier les empreintes (`python verifier_gel.py` doit afficher « Tous les documents gelés sont intacts »).
2. Imprimer cette fiche, la faire signer, la numériser en PDF : `docs/signatures/fiche_gel_S7_signee.pdf`. Une approbation de l'encadrant par courriel est acceptée : l'archiver en PDF dans le même dossier.
3. Commiter le PDF, puis ajouter au registre (section 4) la date des signatures.
4. Après signature, **aucun** de ces documents n'est modifié ; une correction prend la forme d'un erratum daté (`docs/registre_decisions.md`, règle 6).
