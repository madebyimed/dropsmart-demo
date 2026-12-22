"""DropSmart : démonstration en trois modes reliés (Client, Pilotage, Fournisseur).

Lancer : streamlit run app.py
"""
import secrets
from datetime import timedelta

import segno
import streamlit as st

import interface as ui
from coeur.donnees import nouvelle_demo
from coeur.etat import maintenant
from vues import client, fournisseur, pilotage
from vues.pilotage import agir

MODES = {
    "client": ("Client", ":material/storefront:", client.afficher),
    "pilotage": ("Pilotage", ":material/monitoring:", pilotage.afficher),
    "fournisseur": ("Fournisseur", ":material/inventory_2:", fournisseur.afficher),
}


# ---------- démonstration partagée ----------

@st.cache_resource
def demonstrations():
    """Une démonstration par code, gardée en mémoire du serveur. Rien n'est écrit sur disque."""
    return {}


def charger():
    toutes = demonstrations()
    limite = maintenant() - timedelta(hours=12)
    for ancien in [k for k, d in list(toutes.items()) if d.vue_le < limite]:
        toutes.pop(ancien, None)
    code = st.query_params.get("demo", "").upper()
    if not (code.isalnum() and 4 <= len(code) <= 8):
        code = "".join(secrets.choice("ABCDEFGHJKMNPQRSTUVWXYZ23456789") for _ in range(5))
    demo = toutes.setdefault(code, None) or nouvelle_demo()
    toutes[code] = demo
    demo.vue_le = maintenant()
    return code, demo


def aller(mode, **choix):
    st.session_state.mode = mode
    st.session_state.remonter = True
    for cle, valeur in choix.items():
        st.session_state[cle] = valeur


def recommencer(code):
    ancienne = demonstrations().get(code)
    neuve = nouvelle_demo()
    neuve.version = (ancienne.version if ancienne else 0) + 1   # prévient les autres écrans
    demonstrations()[code] = neuve
    for cle in ("vue", "article", "suivie", "erreur"):
        st.session_state.pop(cle, None)
    st.session_state.mode = "client"


# ---------- barre du haut ----------

def a_faire(demo, mode):
    n = {"client": lambda c: c.demo and c.statut == "recue",
         "fournisseur": lambda c: c.statut in ("confirmee", "affectee"),
         "pilotage": lambda c: c.statut in ("expediee", "bloquee") or (c.statut == "recue" and not c.demo)}[mode]
    return sum(map(n, demo.commandes))


def suite(demo, c):
    """Prochaine étape de la commande suivie : texte, puis soit l'action si le bon mode est ouvert,
    soit le bouton qui y mène."""
    mode, f = st.session_state.mode, c.fournisseur
    p, chez = demo.produits[c.ref].nom.lower(), f"Aller au fournisseur {f}"
    chez_lui = mode == "fournisseur" and st.session_state.get("fournisseur", "A") == f
    pilote = mode == "pilotage"
    vers_four = (aller, ("fournisseur",), dict(fournisseur=f))
    vers_pilote = ("Aller au pilotage", aller, ("pilotage",), {})
    nouvelle = [("Nouvelle commande", aller, ("client",), dict(vue="boutique"))]
    if c.statut == "recue":
        return f"{c.id} est reçue. Le client doit la confirmer.", (
            [] if mode == "client" and st.session_state.get("vue") == "message"
            else [("Voir le message", aller, ("client",), dict(vue="message", suivie=c.id))])
    if c.statut == "confirmee":
        return f"{c.quantite} × {p} réservé chez le fournisseur {f}. Il doit répondre.", (
            [("Accepter", agir, (demo.accepter, c.id), {}), ("Refuser", agir, (demo.refuser, c.id), {})]
            if chez_lui else [(chez, *vers_four)])
    if c.statut == "affectee":
        return f"Le fournisseur {f} prépare le colis.", [
            ("Remis au livreur", agir, (demo.expedier, c.id), {}) if chez_lui else (chez, *vers_four)]
    if c.statut == "bloquee":
        return "Aucun fournisseur ne peut servir. L’équipe décide.", [
            ("Chercher à nouveau", agir, (demo.chercher_fournisseur, c.id), {}) if pilote else vers_pilote]
    if c.statut == "expediee":
        return "Le colis est chez le livreur. L’équipe note le résultat.", (
            [("Livrée et payée", agir, (demo.livrer, c.id), {}), ("Refusée", agir, (demo.refuser_colis, c.id), {})]
            if pilote else [vers_pilote])
    if c.statut == "livree":
        return f"{c.id} est payée : {ui.tnd(demo.resultat(c), signe=True)} hors taxes.", nouvelle
    if c.statut == "refusee":
        return (f"{c.id} est refusée : {ui.tnd(demo.resultat(c), signe=True)} hors taxes. "
                "Le produit est revenu en stock."), nouvelle
    return f"{c.id} est annulée. Rien n’est parti.", nouvelle


def parcours(demo):
    c = demo.derniere_demo()
    if c is None:
        return
    niveau = {"recue": 0, "annulee": 0, "confirmee": 1, "bloquee": 1, "affectee": 2, "expediee": 3,
              "livree": 4, "refusee": 4}[c.statut]
    noms = ["Commandée", "Confirmée", "Préparée", "En livraison", "Refusée" if c.statut == "refusee" else "Livrée et payée"]
    if c.statut == "annulee":
        noms[0] = "Annulée"
    etapes = "".join(f'<div class="{"ici" if i == niveau else "fait" if i < niveau else ""}">{nom}</div>'
                     for i, nom in enumerate(noms))
    texte, boutons = suite(demo, c)
    with st.container(key="parcours", horizontal=True, vertical_alignment="center"):
        ui.html(f'<div class="ds-trajet" role="img" aria-label="{noms[niveau]}, étape {niveau + 1} sur 5">{etapes}</div>')
        ui.html(f'<div><span class="ds-court">{noms[niveau]}. </span>{ui.e(texte)}</div>')
        for i, (nom, action, args, choix) in enumerate(boutons):
            st.button(nom, key="suite_refus" if i else "suite", on_click=action, args=args, kwargs=choix)


def adresse(code, mode):
    base = (st.context.url or "").split("?")[0].replace("/~/+", "").rstrip("/")
    return f"{base}/?demo={code}&mode={mode}"


def partage(code):
    lien = adresse(code, "client")
    local = "localhost" in lien or "127.0.0.1" in lien or not lien.startswith("http")
    ui.html("<h3>Commander depuis un téléphone</h3>")
    if local:
        ui.html("<p>Le QR code apparaîtra quand l’application sera en ligne. Sur cet ordinateur, ouvrez les liens "
                "dans plusieurs fenêtres : elles suivent la même commande.</p>")
    else:
        qr = segno.make(lien, error="m").svg_data_uri(scale=6, border=1, dark=ui.ENCRE)
        ui.html(f'<img src="{qr}" alt="QR code vers la boutique" style="width:220px;display:block;margin:0 auto">'
                "<p>Ce qui est commandé sur le téléphone apparaît aussitôt sur cet écran.</p>")
    ui.html("".join(f'<p><a href="{adresse(code, m)}" target="_blank" style="color:{ui.VERT}">'
                    f"Ouvrir {nom} dans une fenêtre</a></p>" for m, (nom, _, _) in MODES.items()))
    ui.html(f'<p class="ds-gris">Code de cette démonstration : {code}. Données simulées, gardées 12 heures au plus. '
            "N’entrez pas de vraies coordonnées.</p>")


def barre(code, demo):
    with st.container(key="barre"):
        with st.container(key="barre_haut", horizontal=True, vertical_alignment="center"):
            with st.container(key="barre_logo", width="content"):
                ui.html(f'<img class="ds-logo" src="{ui.fichier("logo_blanc.svg")}" alt="DropSmart">')
            with st.container(key="modes", horizontal=True, width="content"):
                for cle, (nom, symbole, _) in MODES.items():
                    n = a_faire(demo, cle)
                    st.button(f"{nom} ({n})" if n else nom, key=f"mode_{cle}", icon=symbole,
                              type="primary" if st.session_state.mode == cle else "secondary",
                              on_click=aller, args=(cle,))
            with st.container(key="outils", horizontal=True, width="content"):
                with st.popover("Partager", icon=":material/qr_code_2:", type="tertiary"):
                    partage(code)
                st.button("Réinitialiser", icon=":material/restart_alt:", type="tertiary", key="reinitialiser",
                          help="Remet les stocks et les commandes de départ", on_click=recommencer, args=(code,))
        parcours(demo)


# ---------- mise à jour entre fenêtres ----------

@st.fragment(run_every=2)
def veille(code, version):
    demo = demonstrations().get(code)
    if demo is not None and demo.version != version:
        st.rerun()


def main():
    st.set_page_config(page_title="DropSmart", page_icon=str(ui.DOSSIER / "icone.png"), layout="wide",
                       initial_sidebar_state="collapsed")
    ui.style()
    code, demo = charger()
    version = demo.version
    if "mode" not in st.session_state:
        demande = st.query_params.get("mode", "client")
        st.session_state.mode = demande if demande in MODES else "client"
    mode = st.session_state.mode
    if dict(st.query_params) != {"demo": code, "mode": mode}:
        st.query_params.from_dict({"demo": code, "mode": mode})

    barre(code, demo)
    MODES[mode][2](demo)
    ui.html('<div class="ds-bas">Démonstration DropSmart, projet académique UVT 2026-2027. '
            "Données, commandes et messages simulés.</div>")

    ui.remonter()
    # Pas de mise à jour automatique pendant la saisie du formulaire.
    if not (mode == "client" and st.session_state.get("vue") == "commande"):
        veille(code, version)


main()
