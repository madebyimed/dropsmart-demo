"""Parcours d'une commande à travers les trois modes, par les vrais boutons."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).parent.parent / "app.py")


def lancer():
    at = AppTest.from_file(APP, default_timeout=20).run()
    assert not at.exception
    return at


def clic(at, cle):
    at.button(key=cle).click().run()
    assert not at.exception, at.exception
    return at


def page(at):
    return " ".join(h.proto.body for h in at.get("html"))


def test_de_la_boutique_a_la_marge():
    at = lancer()
    assert "En stock, 17 disponibles" in page(at)
    clic(at, "commander")
    at.number_input(key="f_quantite").set_value(2).run()
    clic(at, "envoyer")
    clic(at, "confirmer")
    clic(at, "suite")                        # aller au fournisseur
    assert "disponible 12 → 10" in page(at)
    clic(at, "suite")                        # accepter
    clic(at, "suite")                        # remis au livreur
    assert "stock du fournisseur A 12 → 10" in page(at)
    clic(at, "suite")                        # aller au pilotage
    clic(at, "suite")                        # livrée et payée
    assert "Livrée et payée" in page(at)
    clic(at, "mode_client")
    assert "Colis reçu et payé" in page(at)
    clic(at, "nouvelle")
    assert "En stock, 15 disponibles" in page(at)


def test_retrait_visible_en_boutique():
    at = lancer()
    assert "Balance de cuisine" in page(at)
    clic(at, "mode_pilotage")
    clic(at, "vente_balance")
    clic(at, "mode_client")
    assert "Balance de cuisine" not in page(at)


def test_formulaire_incomplet():
    at = clic(lancer(), "commander")
    at.text_input(key="f_nom").set_value(" ").run()
    clic(at, "envoyer")
    assert "Remplissez le nom" in page(at)


def test_stock_declare_par_le_fournisseur():
    at = clic(lancer(), "mode_fournisseur")
    at.selectbox(key="art_A").set_value("lampe").run()
    at.number_input(key="qte_A_lampe_0").set_value(7).run()
    clic(at, "enr_A")
    clic(at, "mode_client")
    assert "En stock, 7 disponibles" in page(at)
