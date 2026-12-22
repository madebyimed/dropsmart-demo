# DropSmart : démonstration en trois modes

Une commande passée dans le mode **Client** change aussitôt les quantités et les statuts dans les modes **Pilotage** (l'équipe DropSmart) et **Fournisseur**. Toutes les données sont simulées.

## Lancer sur un ordinateur

Il faut Python 3.11 ou plus récent. Dans un terminal ouvert dans ce dossier :

```
pip install -r requirements.txt
streamlit run app.py
```

La page s'ouvre sur http://localhost:8501. Aucune connexion Internet n'est nécessaire ensuite.

## Mettre en ligne, pour le QR code

1. Créer un dépôt GitHub et y déposer **le contenu** de ce dossier : `app.py` doit se trouver à la racine.
2. Vérifier que les dossiers `assets`, `coeur`, `vues` et `.streamlit` sont bien présents. Le dernier est caché sur Mac : Cmd + Maj + point pour l'afficher.
3. Sur https://share.streamlit.io : **Create app**, choisir le dépôt, la branche `main` et le fichier `app.py`. Choisir une adresse courte dans **App URL**.
4. Si le dépôt est privé, l'application l'est aussi. Dans **App settings**, **Sharing**, choisir « This app is public and searchable », sinon le jury ne pourra pas l'ouvrir.
5. Ouvrir l'adresse, puis **Partager**, et tester le QR code avec un téléphone qui n'est pas connecté à votre compte Streamlit.

Sans visite pendant 12 heures, l'application se met en veille. L'ouvrir quelques minutes avant la soutenance.

## Présenter en trois minutes

1. **Client** : Commander, Envoyer la commande, Oui, je confirme.
2. Le bouton orange du bandeau mène à l'étape suivante, puis fait l'action une fois sur place.
3. **Fournisseur** : montrer 12 qui devient 11 dans « Vos articles », accepter, remettre au livreur.
4. **Pilotage** : montrer la même quantité, noter « Livrée et payée », ouvrir « Marge par produit ».
5. Pour montrer la règle du projet : retirer la balance de cuisine (−4,61 TND par commande livrée). Elle disparaît de la boutique.

Variante : le fournisseur A refuse, la demande passe au fournisseur B. Si B refuse aussi, l'équipe décide.

**Réinitialiser** remet les stocks et les commandes de départ.

## Plusieurs écrans

L'adresse contient un code, par exemple `?demo=K7M2P`. Toutes les fenêtres et tous les téléphones qui ont ce code voient la même démonstration, avec environ deux secondes de décalage. Un visiteur sans code reçoit sa propre démonstration. Les données restent en mémoire, douze heures au plus, et disparaissent si l'application redémarre.

## Règles appliquées

| Moment | En stock | Réservé | Disponible |
|---|---|---|---|
| Le client commande | inchangé | inchangé | inchangé |
| Le client confirme | inchangé | +1 | −1 |
| Le fournisseur refuse | inchangé | −1 | +1 |
| Colis remis au livreur | −1 | −1 | inchangé |
| Colis refusé par le client | +1 | inchangé | +1 |

- Statuts d'un article : En stock, Stock bas (3 ou moins), Rupture, Retiré.
- Fournisseur choisi : prix d'achat au plus 3 TND au-dessus de la référence, stock suffisant, puis meilleur taux d'acceptation, puis délai le plus court.
- Verdict : moins de 30 colis, données insuffisantes ; 12 TND ou plus, garder ; de 0 à 12, corriger ; négatif, arrêter.

## Ce qui reste à valider

- Porte-manteau : 90 TND, achat 37 ou 40, sans devis.
- Prix et stocks du fournisseur B pour les cinq autres articles : inventés pour la démonstration.
- Droits d'utilisation des photos du porte-manteau.

## Modifier

| Pour changer | Ouvrir |
|---|---|
| Articles, prix, stocks, commandes de départ | `coeur/donnees.py` |
| Formules de marge et seuils | `coeur/calculs.py` |
| Statuts, stock, choix du fournisseur | `coeur/etat.py` |
| Textes et disposition des écrans | `vues/` |
| Couleurs, police, icônes | `interface.py` |

Après un changement : `pip install pytest`, puis `python -m pytest`. Les 15 tests vérifient les chiffres du business plan, les stocks et les trois modes.

Police Jost, licence SIL Open Font (`assets/LICENCE_JOST.txt`).
