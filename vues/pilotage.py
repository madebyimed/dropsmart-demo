"""Mode Pilotage : l'espace de l'équipe DropSmart."""
import streamlit as st

import interface as ui
from coeur.calculs import SEUIL_COLIS, SEUIL_MARGE
from coeur.etat import ECART_PRIX_MAX, STATUTS, TERMINEES, ActionImpossible


def agir(action, *args):
    try:
        action(*args)
    except ActionImpossible as err:
        st.toast(str(err))


def afficher(demo):
    a_decider = [c for c in demo.commandes if c.statut in ("recue", "bloquee", "expediee")]
    with st.container(key="sec_pilotage"):
        n = len(a_decider)
        ui.html(f'<div class="ds-tete"><h1>{n if n else "Aucune"} commande{"s" if n > 1 else ""} à traiter</h1>'
                '<span class="ds-gris">Réservé à l’équipe DropSmart</span></div>')
        chiffres(demo)
    with st.container(key="sec_articles"):
        vues = st.tabs(["Articles et stock", "Commandes", "Marge par produit", "Journal"])
        with vues[0]:
            articles(demo)
        with vues[1]:
            commandes(demo)
        with vues[2]:
            marges(demo)
        with vues[3]:
            journal(demo.journal)
    decisions(demo, a_decider)


def chiffres(demo):
    en_cours = [c for c in demo.commandes if c.statut not in TERMINEES]
    dispo = sum(demo.disponible(r) for r in demo.produits)
    reserve = sum(o.reserve for o in demo.offres.values())
    marge = demo.marge_moyenne()
    ui.html(f'''<div class="ds-cles">
<div><b>{len(en_cours)}</b>commandes en cours</div>
<div><b>{dispo}</b>unités disponibles chez les fournisseurs</div>
<div><b>{reserve}</b>unités réservées</div>
<div><b{' class="ds-neg"' if marge < 0 else ''}>{ui.tnd(marge, decimales=2).replace(chr(160) + "TND", "<em>TND</em>")}</b>de marge par commande livrée, seuil {SEUIL_MARGE:.0f}</div></div>''')


def articles(demo):
    def cellule(o):
        if not demo.prix_accepte(o):
            return f'<span class="ds-gris">{o.disponible}<small>{ui.tnd(o.prix)}, écarté</small></span>'
        return f"{o.disponible}<small>{ui.tnd(o.prix)}</small>"

    lignes = []
    for ref, p in demo.produits.items():
        offres = [demo.offres[(ref, code)] for code in demo.fournisseurs]
        dernier = max((o for o in offres if o.mouvement_le), key=lambda o: o.mouvement_le, default=None)
        mouvement = (f"{ui.e(dernier.mouvement)}<small>Fournisseur {dernier.fournisseur}, "
                     f"{ui.heure(dernier.mouvement_le)}</small>" if dernier else '<span class="ds-gris">Aucun</span>')
        lignes.append(("" if p.en_vente else "off", [
            ui.article(p), ui.tnd(p.prix), *map(cellule, offres), sum(o.reserve for o in offres),
            f'<span class="nb">{demo.disponible(ref)}</span>', ui.pastille(demo.statut_article(ref)), mouvement]))
    ui.tableau([("Article", ""), ("Prix client", "d pc"), ("Fournisseur A", "d pc"), ("Fournisseur B", "d pc"),
                ("Réservé", "d pc"), ("Disponible", "d"), ("Statut", ""), ("Dernier mouvement", "pc")], lignes)
    a, b = demo.fournisseurs["A"], demo.fournisseurs["B"]
    ui.html(f'<p class="ds-gris" style="font-size:16px;padding-top:14px">Une commande confirmée va au fournisseur qui a le stock '
            f"et accepte le plus souvent : A {a.taux:.0%}, prêt en {a.delai} ; B {b.taux:.0%}, prêt en {b.delai}. "
            f"Un prix supérieur de plus de {ECART_PRIX_MAX:.0f} TND à la référence écarte l’offre.</p>".replace("%", "\u00a0%"))


def commandes(demo):
    lignes = []
    for c in demo.commandes:
        r = demo.resultat(c)
        resultat = ('<span class="ds-gris">En cours</span>' if r is None else
                    f'<span class="{"ds-neg" if r < 0 else ""}">{ui.tnd(r, signe=True)}</span>')
        four = f"Fournisseur {c.fournisseur}" if c.fournisseur else "Aucun"
        if c.refus:
            four += f"<small>Refus de {' et '.join(c.refus)}</small>"
        lignes.append([f"<b>{c.id}</b><small>{ui.heure(c.creee)}</small>",
                       ui.article(demo.produits[c.ref], f"Quantité {c.quantite}"), f"{ui.e(c.client)}<small>{ui.e(c.zone)}</small>",
                       four, ui.statut_commande(c) + (f"<small>{ui.e(c.motif)}</small>" if c.motif else ""), resultat])
    ui.tableau([("Commande", "n"), ("Article", "pc"), ("Client", "pc"), ("Fournisseur", "pc"), ("Statut", ""),
                ("Résultat HT", "d")], lignes)
    ui.html('<p class="ds-gris" style="font-size:16px;padding-top:14px">Le résultat déduit l’achat, la publicité, '
            "l’emballage, l’encaissement et les retours. Une commande refusée ou annulée coûte de l’argent.</p>")


def decisions(demo, liste):
    with st.container(key="sec_decisions"):
        ui.html(f'<div class="ds-tete" style="justify-content:flex-start;align-items:center;gap:16px">'
                f'{ui.icone("camion", 48)}<h2>À traiter par l’équipe</h2></div>')
        if not liste:
            ui.html("<p>Aucune commande à traiter. Un colis remis au livreur arrive ici.</p>")
        with st.container(key="liste_actions"):
            for c in liste:
                with st.container(key=f"act_{c.id}", horizontal=True):
                    detail = {"recue": "Le client n’a pas encore répondu", "bloquee": "Aucun fournisseur disponible",
                              "expediee": f"Le livreur encaisse {ui.tnd(demo.total(c))}"}[c.statut]
                    ui.html(f'<div class="ds-ligne">{ui.article(demo.produits[c.ref], f"{c.id}, quantité {c.quantite}")}'
                            f'<span>{ui.statut_commande(c)}<small>{ui.e(c.client)}, {ui.e(c.zone)}. {detail}</small></span></div>')
                    if c.statut == "recue":
                        st.button("Confirmée au téléphone", key=f"tel_{c.id}", on_click=agir,
                                  args=(demo.confirmer, c.id, "Pilotage"))
                        st.button("Annuler", key=f"ann_{c.id}", on_click=agir,
                                  args=(demo.annuler, c.id, "Sans réponse du client", "Pilotage"))
                    elif c.statut == "bloquee":
                        st.button("Chercher à nouveau", key=f"rel_{c.id}", type="primary", on_click=agir,
                                  args=(demo.chercher_fournisseur, c.id))
                        st.button("Annuler", key=f"ann_{c.id}", on_click=agir,
                                  args=(demo.annuler, c.id, "Aucun fournisseur", "Pilotage"))
                    else:
                        st.button("Livrée et payée", key=f"liv_{c.id}", type="primary", on_click=agir,
                                  args=(demo.livrer, c.id))
                        st.button("Refusée", key=f"ref_{c.id}", on_click=agir, args=(demo.refuser_colis, c.id))


def marges(demo):
    bilans = {r: demo.bilan(r) for r in demo.produits}
    valeurs = [b["marge"] or 0 for b in bilans.values()] + [SEUIL_MARGE]
    bas, haut = min(0, min(valeurs)) * 3.2, max(valeurs) * 1.28     # place pour les étiquettes
    x = lambda v: (v - bas) / (haut - bas) * 100
    lignes = (f'<div class="ds-marge legende" style="border:0"><span></span><div class="ds-axe legende">'
              f'<span style="left:{x(0):.1f}%">0</span><span style="left:{x(SEUIL_MARGE):.1f}%">Seuil {SEUIL_MARGE:.0f} TND</span></div>'
              '<span></span></div>')
    for ref, b in bilans.items():
        p, m = demo.produits[ref], b["marge"]
        classe = "neg" if m is not None and m < 0 else "peu" if b["expediees"] < SEUIL_COLIS else ""
        if m is None:
            barre = f'<span style="left:{x(0) + 1:.1f}%">Aucune livraison</span>'
        else:
            g, d = sorted((x(0), x(m)))
            cote = f"left:{d:.1f}%;padding-left:10px" if m >= 0 else f"right:{100 - g:.1f}%;padding-right:10px"
            bulle = (f"{p.nom} : {ui.tnd(m, decimales=2)} par commande livrée. {b['livrees']} livrées, "
                     f"{b['refusees']} refusées sur {b['expediees']} colis.")
            barre = (f'<i class="{classe}" title="{ui.e(bulle)}" style="left:{g:.1f}%;width:{d - g:.1f}%"></i>'
                     f'<span style="{cote}">{ui.tnd(m, decimales=2)}</span>')
        v = b["verdict"]
        note = (f"{b['expediees']} colis sur les {SEUIL_COLIS} nécessaires" if v == "Données insuffisantes"
                else f"{b['livrees']} livrées sur {b['expediees']} colis")
        if not p.en_vente:
            note = "Retiré de la boutique"
        lignes += (f'<div class="ds-marge">{ui.article(p)}<div class="ds-axe"><u style="left:{x(0):.1f}%"></u>'
                   f'<u class="seuil" style="left:{x(SEUIL_MARGE):.1f}%"></u>{barre}</div>'
                   f'<span class="ds-gras">{v}<small style="font-weight:400">{note}</small></span></div>')
    ui.html("<p>Marge par commande livrée, après publicité, refus et retours, en TND hors taxes. "
            "Les produits en vert pâle n’ont pas encore assez de colis pour décider.</p>")
    ui.html(f'<div class="ds-marges">{lignes}</div>')

    with st.container(key="liste_verdicts"):
        for ref, b in bilans.items():
            p = demo.produits[ref]
            if b["verdict"] == "Arrêter" or not p.en_vente:
                with st.container(key=f"act_vente_{ref}", horizontal=True):
                    texte = (f"{p.nom} perd {ui.tnd(abs(b['marge']), decimales=2)} par commande livrée." if p.en_vente
                             else f"{p.nom} n’est plus proposé aux clients.")
                    ui.html(f'<div class="ds-ligne" style="min-height:46px">{ui.e(texte)}</div>')
                    st.button("Retirer de la boutique" if p.en_vente else "Remettre en vente", key=f"vente_{ref}",
                              type="primary" if p.en_vente else "secondary", on_click=agir,
                              args=(demo.mettre_en_vente, ref, not p.en_vente))
    with st.expander("Voir les chiffres"):
        ui.tableau([("Article", ""), ("Reçues", "d pc"), ("Expédiées", "d pc"), ("Livrées", "d"), ("Refusées", "d"),
                    ("Résultat total", "d pc"), ("Marge", "d")],
                   [[ui.article(demo.produits[r]), b["recues"], b["expediees"], b["livrees"], b["refusees"],
                     ui.tnd(b["total"], decimales=0), "Aucune" if b["marge"] is None else ui.tnd(b["marge"], decimales=2)]
                    for r, b in bilans.items()])


def journal(evenements, vide="Rien pour le moment. Chaque action des trois modes s’inscrit ici."):
    if not evenements:
        ui.html(f'<div class="ds-vide" style="border:0">{ui.icone("barres", 64)}<p>{vide}</p></div>')
        return
    ui.html('<div class="ds-journal">' + "".join(
        f'<div><span class="ds-gris">{ev.heure:%H:%M:%S}</span><span>{ev.acteur}</span>'
        f'<span class="ds-gras">{ev.commande}</span><span>{ui.e(ev.texte)}</span></div>'
        for ev in evenements[:40]) + "</div>")
