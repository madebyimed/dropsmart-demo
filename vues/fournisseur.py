"""Mode Fournisseur : demandes, colis à remettre, articles et stock.

Le fournisseur ne voit ni le téléphone du client, ni le prix de vente, ni la marge.
"""
import streamlit as st

import interface as ui
from vues.pilotage import agir, journal


def choisir(code):
    st.session_state.fournisseur = code


def afficher(demo):
    code = st.session_state.get("fournisseur", "A")
    miennes = [c for c in demo.commandes if c.fournisseur == code]
    demandes = [c for c in miennes if c.statut == "confirmee"]
    colis = [c for c in miennes if c.statut == "affectee"]
    offres = [o for o in demo.offres.values() if o.fournisseur == code]
    payees = [c for c in miennes if c.statut == "livree"]

    with st.container(key="sec_fournisseur"):
        n = len(demandes)
        with st.container(key="act_entete_four", horizontal=True):
            ui.html(f'<h1>{n if n else "Aucune"} demande{"s" if n > 1 else ""} à accepter'
                    + (f", {len(colis)} colis à remettre" if colis else "") + "</h1>")
            for f in demo.fournisseurs.values():
                nb = sum(c.fournisseur == f.code and c.statut in ("confirmee", "affectee") for c in demo.commandes)
                st.button(f"{f.nom} ({nb})" if nb else f.nom, key=f"four_{f.code}", on_click=choisir, args=(f.code,),
                          type="primary" if f.code == code else "secondary")
        ui.html(f'''<div class="ds-cles">
<div><b>{sum(o.stock for o in offres)}</b>unités en stock</div>
<div><b>{sum(o.reserve for o in offres)}</b>unités réservées</div>
<div><b>{sum(max(0, o.disponible) for o in offres)}</b>unités disponibles</div>
<div><b>{sum(demo.prix_achat(c) * c.quantite for c in payees):.0f}<em>TND</em></b>à recevoir pour {len(payees)} commande{"s" if len(payees) > 1 else ""} livrée{"s" if len(payees) > 1 else ""}</div></div>''')

        with st.container(key="liste_demandes"):
            for c in demandes:
                with st.container(key=f"act_dem_{c.id}", horizontal=True):
                    ligne(demo, c, f"Vous recevrez {ui.tnd(demo.prix_achat(c) * c.quantite)}")
                    st.button("Accepter", key=f"acc_{c.id}", type="primary", on_click=agir, args=(demo.accepter, c.id))
                    st.button("Refuser", key=f"non_{c.id}", on_click=agir, args=(demo.refuser, c.id))
            for c in colis:
                with st.container(key=f"act_col_{c.id}", horizontal=True):
                    ligne(demo, c, f"Étiquette : {ui.e(c.client)}")
                    st.button("Remis au livreur", key=f"exp_{c.id}", type="primary", on_click=agir, args=(demo.expedier, c.id))
            if not demandes and not colis:
                ui.html(f'<div class="ds-vide">{ui.icone("carton", 56)}<p>Rien à faire. Une commande confirmée par le client arrive ici aussitôt.</p></div>')

    with st.container(key="sec_stock"):
        ui.html(f'<div class="ds-tete" style="justify-content:flex-start;align-items:center;gap:16px">'
                f'{ui.icone("carton", 48)}<h2>Vos articles</h2></div>')
        articles(demo, offres)
        declarer(demo, code, offres)

    with st.container(key="sec_historique"):
        ui.html("<h2>Vos commandes</h2>")
        ui.tableau([("Commande", "n"), ("Article", "pc"), ("Livraison", "pc"), ("Statut", ""), ("Pour vous", "d")],
                   [[f"<b>{c.id}</b><small>{ui.heure(c.creee)}</small>", ui.article(demo.produits[c.ref], f"Quantité {c.quantite}"),
                     ui.e(c.zone), ui.statut_commande(c),
                     "Retour en stock" if c.statut == "refusee" else ui.tnd(demo.prix_achat(c) * c.quantite)]
                    for c in miennes])
        ui.html('<h2 style="padding-top:20px">Dernières mises à jour</h2>')
        journal([ev for ev in demo.journal if ev.fournisseur == code],
                "Rien pour le moment. Les commandes et les stocks modifiés s’inscrivent ici.")


def ligne(demo, c, detail):
    ui.html(f'<div class="ds-ligne">{ui.article(demo.produits[c.ref], f"{c.id}, quantité {c.quantite}")}'
            f"<span>{ui.statut_commande(c)}<small>{detail}, livraison à {ui.e(c.zone)}</small></span></div>")


def articles(demo, offres):
    lignes = []
    for o in offres:
        mouvement = (f"{ui.e(o.mouvement)}<small>{ui.heure(o.mouvement_le)}</small>" if o.mouvement
                     else '<span class="ds-gris">Aucun</span>')
        lignes.append([ui.article(demo.produits[o.ref]), ui.tnd(o.prix), o.stock, o.reserve,
                       f'<span class="nb">{o.disponible}</span>', ui.pastille(demo.statut_offre(o)), mouvement])
    ui.tableau([("Article", ""), ("Votre prix", "d pc"), ("En stock", "d pc"), ("Réservé", "d pc"),
                ("Disponible", "d"), ("Statut", ""), ("Dernier mouvement", "pc")], lignes)


def enregistrer(demo, code):
    ref = st.session_state[f"art_{code}"]
    agir(demo.regler_stock, ref, code, int(st.session_state[f"qte_{code}_{ref}_{demo.offres[(ref, code)].stock}"]))


def declarer(demo, code, offres):
    """Le fournisseur déclare son stock : la boutique et le pilotage suivent."""
    with st.container(key="declarer", horizontal=True, vertical_alignment="bottom"):
        ref = st.selectbox("Mettre à jour le stock de", [o.ref for o in offres], key=f"art_{code}", width=320,
                           format_func=lambda r: demo.produits[r].nom)
        o = demo.offres[(ref, code)]
        st.number_input("Quantité en stock", o.reserve, 999, o.stock, key=f"qte_{code}_{ref}_{o.stock}", width=200)
        st.button("Enregistrer", key=f"enr_{code}", on_click=enregistrer, args=(demo, code))
