"""Règles de calcul, de stock et d'affectation. Lancer : pytest"""
import pytest

from coeur import calculs
from coeur.donnees import nouvelle_demo
from coeur.etat import ActionImpossible

PM = "porte_manteau"


@pytest.fixture
def demo():
    return nouvelle_demo()


def commande(demo, ref=PM, q=1):
    return demo.commander(ref, q, "Client test", "00 000 000", "Tunis", "1, rue de la Démonstration")


# ---------- chiffres du business plan ----------

def test_resultats_du_plan():
    r = calculs.resultat_commande
    assert r("livree", 90, 37, 10.40) == pytest.approx(28.43, abs=0.01)
    assert r("livree", 90, 40, 10.40) == pytest.approx(25.90, abs=0.01)
    assert r("refusee", 90, 37, 10.40) == pytest.approx(-19.95, abs=0.01)
    assert r("annulee", 90, 37, 10.40) == pytest.approx(-10.40, abs=0.01)
    assert r("expediee", 90, 37, 10.40) is None


def test_marge_moyenne_du_plan():
    livrees = 2400
    expediees = livrees / 0.70
    recues = expediees / 0.75
    total = calculs.resultat_historique(90, 37, recues, expediees, livrees, 10.40)
    assert total / livrees == pytest.approx(14.92, abs=0.01)


def test_marges_et_verdicts_du_guide(demo):
    attendu = {"evier": (17.00, "Garder"), "coupe": (22.24, "Garder"), "lampe": (6.80, "Corriger"),
               "balance": (-4.61, "Arrêter"), "epices": (17.94, "Données insuffisantes")}
    for ref, (marge, verdict) in attendu.items():
        b = demo.bilan(ref)
        assert b["marge"] == pytest.approx(marge, abs=0.01) and b["verdict"] == verdict


# ---------- stock et statuts ----------

def test_parcours_complet(demo):
    a = demo.offres[(PM, "A")]
    assert (a.stock, a.reserve, demo.disponible(PM)) == (12, 0, 17)
    c = commande(demo)
    assert demo.disponible(PM) == 17                       # rien avant la confirmation
    demo.confirmer(c.id)
    assert (c.fournisseur, a.stock, a.reserve, demo.disponible(PM)) == ("A", 12, 1, 16)
    demo.accepter(c.id)
    demo.expedier(c.id)
    assert (a.stock, a.reserve, demo.disponible(PM)) == (11, 0, 16)
    demo.livrer(c.id)
    assert c.statut == "livree" and demo.resultat(c) == pytest.approx(28.43, abs=0.01)


def test_colis_refuse_revient_en_stock(demo):
    c = commande(demo, q=2)
    for action in (demo.confirmer, demo.accepter, demo.expedier, demo.refuser_colis):
        action(c.id)
    assert demo.disponible(PM) == 17 and demo.resultat(c) < -19.95


def test_relais_puis_decision_humaine(demo):
    a, b = demo.offres[(PM, "A")], demo.offres[(PM, "B")]
    c = commande(demo)
    demo.confirmer(c.id)
    demo.refuser(c.id)
    assert (c.fournisseur, c.statut, a.reserve, b.reserve) == ("B", "confirmee", 0, 1)
    demo.refuser(c.id)
    assert (c.fournisseur, c.statut, b.reserve) == (None, "bloquee", 0)
    demo.chercher_fournisseur(c.id)
    assert c.statut == "confirmee" and demo.disponible(PM) == 16


def test_fournisseur_trop_cher_ecarte(demo):
    assert demo.offres[("epices", "B")].stock == 6
    assert demo.disponible("epices") == 2 and demo.quantite_max("epices") == 2
    for _ in range(2):
        demo.confirmer(commande(demo, "epices").id)
    assert demo.statut_article("epices") == "Rupture"
    with pytest.raises(ActionImpossible):
        commande(demo, "epices")


def test_stock_declare(demo):
    assert demo.statut_article("lampe") == "Rupture"
    demo.regler_stock("lampe", "A", 8)
    assert demo.disponible("lampe") == 8 and demo.statut_article("lampe") == "En stock"
    with pytest.raises(ActionImpossible):
        demo.regler_stock("lampe", "B", 0)                 # une unité est réservée


def test_double_clic_sans_effet(demo):
    c = commande(demo)
    demo.confirmer(c.id)
    with pytest.raises(ActionImpossible):
        demo.confirmer(c.id)
    assert demo.offres[(PM, "A")].reserve == 1


def test_produit_retire(demo):
    demo.mettre_en_vente("balance", False)
    assert demo.statut_article("balance") == "Retiré"
    with pytest.raises(ActionImpossible):
        commande(demo, "balance")


def test_stock_jamais_negatif(demo):
    import random
    random.seed(1)
    actions = [demo.confirmer, demo.annuler, demo.accepter, demo.refuser, demo.expedier, demo.livrer,
               demo.refuser_colis, demo.chercher_fournisseur]
    for _ in range(3000):
        try:
            if random.random() < 0.3:
                commande(demo, random.choice(list(demo.produits)), random.randint(1, 3))
            else:
                random.choice(actions)(random.choice(demo.commandes[:25]).id)
        except ActionImpossible:
            pass
    for (ref, code), o in demo.offres.items():
        promis = sum(c.quantite for c in demo.commandes
                     if c.ref == ref and c.fournisseur == code and c.statut in ("confirmee", "affectee"))
        assert 0 <= o.reserve <= o.stock and o.reserve == promis
