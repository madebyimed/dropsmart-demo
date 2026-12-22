"""Données de départ, toutes simulées.

Sources :
- prix, achats, volumes et publicité des cinq articles de cuisine : jeu de
  démonstration du guide de développement du MVP (tableau 5.2) ;
- porte-manteau : prix et coûts du business plan (90, 37 et 40 TND, publicité
  10,40), stocks 12 et 5, à confirmer par un devis ;
- prix et stocks du fournisseur B pour les cinq autres articles : valeurs
  choisies pour montrer les règles, à remplacer par de vrais devis.
"""
from datetime import timedelta

from .etat import Commande, Demo, Fournisseur, Offre, Produit, maintenant

VEDETTE = "porte_manteau"


def nouvelle_demo():
    produits = [
        Produit("porte_manteau", "Porte-manteau en bois", 90, 37, 10.40,
                "Huit patères à des hauteurs différentes et deux tablettes rondes.",
                ("Huit patères", "Deux tablettes", "Socle rond"), 1, 1, 1),
        Produit("evier", "Organisateur d’évier", 85, 34, 1150 / 120,
                "Le savon, les brosses et l’éponge à leur place, sur un plateau qui récupère l’eau.",
                ("Deux compartiments", "Porte-éponge", "Plateau"), 120, 93, 68),
        Produit("coupe", "Coupe-légumes manuel", 95, 36, 1450 / 150,
                "Des dés réguliers d’un seul geste, directement dans le bac.",
                ("Grille en métal", "Bac transparent", "Sans électricité"), 150, 114, 82),
        Produit("lampe", "Lampe à détecteur", 69, 30, 1010 / 110,
                "Elle s’allume quand vous approchez, sous un meuble ou dans un placard.",
                ("Détecteur de mouvement", "Pose sous meuble", "Lumière blanche"), 110, 82, 58),
        Produit("balance", "Balance de cuisine", 79, 39, 1080 / 90,
                "Un plateau large et un écran lisible, même avec un grand saladier.",
                ("Écran numérique", "Plateau en métal", "Deux touches"), 90, 65, 40),
        Produit("epices", "Support à épices", 99, 40, 350 / 30,
                "Huit bocaux visibles d’un coup d’œil, sur deux étages.",
                ("Deux étages", "Huit bocaux", "Barre de maintien"), 30, 22, 16),
    ]
    offres = [Offre(ref, code, prix, stock) for ref, code, prix, stock in [
        ("porte_manteau", "A", 37, 12), ("porte_manteau", "B", 40, 5),
        ("evier", "A", 34, 24), ("evier", "B", 36, 9),
        ("coupe", "A", 36, 15), ("coupe", "B", 38, 11),
        ("lampe", "A", 30, 0), ("lampe", "B", 32, 1),
        ("balance", "A", 39, 6), ("balance", "B", 41, 4),
        ("epices", "A", 40, 2), ("epices", "B", 45, 6),
    ]]
    fournisseurs = [Fournisseur("A", "24 h", 24, 48, 2), Fournisseur("B", "48 h", 48, 27, 3)]

    t = maintenant()
    lignes = [  # numéro, article, quantité, client, gouvernorat, statut, fournisseur, il y a (heures), motif
        (500, "evier", 1, "Amine B.", "Ariana", "recue", None, 1, ""),
        (499, "evier", 1, "Salma K.", "Tunis", "confirmee", "A", 2, ""),
        (498, "lampe", 1, "Hichem T.", "Ben Arous", "confirmee", "B", 3, ""),
        (497, "coupe", 1, "Nour M.", "La Manouba", "affectee", "A", 5, ""),
        (496, "evier", 2, "Walid J.", "Tunis", "affectee", "B", 20, ""),
        (495, "porte_manteau", 1, "Rim S.", "Ariana", "expediee", "A", 26, ""),
        (494, "coupe", 1, "Yassine H.", "Ben Arous", "expediee", "A", 28, ""),
        (493, "porte_manteau", 1, "Olfa D.", "Tunis", "livree", "A", 50, ""),
        (492, "coupe", 1, "Karim Z.", "La Manouba", "refusee", "A", 52, "Client absent"),
        (491, "evier", 1, "Meriem A.", "Tunis", "livree", "A", 55, ""),
        (490, "epices", 1, "Fares G.", "Ariana", "livree", "A", 74, ""),
        (489, "balance", 1, "Ines R.", "Ben Arous", "annulee", None, 77, "Sans réponse après une relance"),
        (488, "lampe", 1, "Sami L.", "Tunis", "livree", "B", 98, ""),
    ]
    commandes = []
    for num, ref, q, client, zone, statut, four, heures, motif in lignes:
        quand = t - timedelta(hours=heures)
        c = Commande(f"DS-{num:04d}", ref, q, client, "00 000 000", zone, "Adresse de démonstration",
                     statut, quand, four, motif=motif)
        c.etapes = {"recue": quand, statut: quand}
        c.comptee = statut not in ("livree", "refusee", "annulee")   # déjà dans l'historique
        if num == 496:
            c.refus = ["A"]
        commandes.append(c)

    demo = Demo(produits, offres, fournisseurs, commandes, 501)
    for c in commandes:
        if c.statut in ("confirmee", "affectee"):
            o = demo.offres[(c.ref, c.fournisseur)]
            o.reserve += c.quantite
            demo._bouger(o, f"{c.quantite} réservé{'s' if c.quantite > 1 else ''}, {c.id}")
            o.mouvement_le = c.creee
    return demo
