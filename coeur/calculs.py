"""Calculs de DropSmart : résultat par commande, marge par produit, verdict.

Les règles sont celles du business plan 2027-2030 et du guide de développement.
Tous les résultats sont en TND hors taxes.
"""

TVA = 0.19
LIVRAISON = 8.0        # payée par le client, en plus du prix
RETOUR_COLIS = 8.0     # payé par DropSmart quand le colis est refusé
PERTE_REFUS = 0.05     # part du prix d'achat perdue sur un colis refusé
EMBALLAGE = 1.50
ENCAISSEMENT = 0.03    # part du prix TTC gardée par le livreur
RETOURS = 0.02         # part du prix HT perdue en retours après livraison

SEUIL_MARGE = 12.0     # en dessous, le produit est à corriger
SEUIL_COLIS = 30       # en dessous, pas de verdict


def ht(montant_ttc):
    return montant_ttc / (1 + TVA)


def cout_refus(achat_ttc, quantite=1):
    """Ce que coûte un colis refusé à la livraison, hors publicité."""
    return RETOUR_COLIS + PERTE_REFUS * ht(achat_ttc) * quantite


def resultat_livraison(prix_ttc, achat_ttc, quantite=1):
    """Ce que rapporte un colis livré et payé, avant publicité."""
    vente, vente_ht = prix_ttc * quantite, ht(prix_ttc) * quantite
    return (vente_ht - ht(achat_ttc) * quantite - EMBALLAGE
            - ENCAISSEMENT * vente - RETOURS * vente_ht)


def resultat_commande(statut, prix_ttc, achat_ttc, publicite, quantite=1):
    """Résultat d'une commande terminée. None si elle est encore en cours."""
    if statut == "livree":
        return resultat_livraison(prix_ttc, achat_ttc, quantite) - publicite
    if statut == "refusee":
        return -cout_refus(achat_ttc, quantite) - publicite
    if statut == "annulee":
        return -publicite
    return None


def resultat_historique(prix_ttc, achat_ttc, recues, expediees, livrees, publicite):
    """Résultat total d'un lot de commandes terminées."""
    return (livrees * resultat_livraison(prix_ttc, achat_ttc)
            - (expediees - livrees) * cout_refus(achat_ttc)
            - recues * publicite)


def verdict(marge, expediees):
    if marge is None or expediees < SEUIL_COLIS:
        return "Données insuffisantes"
    if marge >= SEUIL_MARGE:
        return "Garder"
    return "Corriger" if marge >= 0 else "Arrêter"
