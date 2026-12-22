"""Mode Client : boutique, formulaire, message de confirmation, suivi."""
import streamlit as st

import interface as ui
from coeur.calculs import LIVRAISON
from coeur.donnees import VEDETTE
from coeur.etat import ActionImpossible

ZONES = ["Tunis", "Ariana", "Ben Arous", "La Manouba"]


def aller(vue, article=None, suivie=None):
    st.session_state.vue = vue
    st.session_state.remonter = True
    st.session_state.pop("erreur", None)
    if article:
        st.session_state.article = article
    if suivie:
        st.session_state.suivie = suivie


def afficher(demo):
    vue = st.session_state.get("vue", "boutique")
    c = demo.commande(st.session_state.get("suivie"))
    if vue == "message" and (c is None or c.statut != "recue"):
        vue = "suivi" if c else "boutique"
    if vue == "suivi" and c is None:
        vue = "boutique"
    ref = st.session_state.get("article", VEDETTE)
    entete(demo)
    with st.container(key="boutique_fond"):
        {"boutique": lambda: boutique(demo, ref), "commande": lambda: formulaire(demo, ref),
         "message": lambda: message(demo, c), "suivi": lambda: suivi(demo, c)}[vue]()


def entete(demo):
    miennes = [c for c in demo.commandes if c.demo]
    with st.container(key="act_entete_client", horizontal=True):
        ui.html('<div class="ds-ligne"><span class="ds-cap">La boutique</span></div>')
        if miennes:
            st.button(f"Mes commandes ({len(miennes)})", key="mes_commandes", on_click=aller,
                      args=("suivi",), kwargs=dict(suivie=miennes[0].id), type="tertiary",
                      icon=":material/local_shipping:")


def disponibilite(demo, ref):
    n, statut = demo.disponible(ref), demo.statut_article(ref)
    if statut == "Rupture":
        return ui.pastille("Rupture")
    if statut == "Stock bas":
        texte = f"Plus que {n} disponible{'s' if n > 1 else ''}"
    else:
        texte = f"En stock, {n} disponibles"
    return ui.pastille(texte).replace("#FFFFFF", ui.PASTILLES[statut])


# ---------- boutique ----------

def boutique(demo, ref):
    if not demo.produits[ref].en_vente:
        ref = VEDETTE if demo.produits[VEDETTE].en_vente else next(
            (r for r, p in demo.produits.items() if p.en_vente), None)
    if ref is None:
        with st.container(key="sec_vide"):
            ui.html("<h1>La boutique est vide pour le moment</h1>")
        return
    p = demo.produits[ref]
    vedette(demo, p)
    grille(demo, ref)
    if ref == VEDETTE:
        ui.html(f'''<div class="ds-moitie"><img src="{ui.fichier("detail_pateres.webp")}" alt="Patères en bois à des hauteurs différentes"><div>
<h2>Huit patères à des hauteurs différentes, pour les manteaux, les écharpes et les chapeaux.</h2><span class="ds-cap">Bois teinté, essence à confirmer</span></div></div>
<div class="ds-moitie"><img src="{ui.fichier("detail_tablettes.webp")}" alt="Tablettes rondes portant une plante et un sac"><div>
<h2>Deux tablettes rondes pour les clés, le sac et une plante.</h2><span class="ds-cap">Dimensions et poids à mesurer</span></div></div>''')
    with st.container(key="sec_questions"):
        ui.html("""<h2>Avant de commander</h2><div class="ds-questions" style="margin-top:26px">
<div><h3>Comment je paie ?</h3><p>Au livreur, à la réception. Le total affiché comprend la livraison.</p></div>
<div><h3>Quand part mon colis ?</h3><p>Après votre réponse à notre message WhatsApp. Sans réponse, rien n’est expédié.</p></div>
<div><h3>Et si je change d’avis ?</h3><p>Vous avez 10 jours ouvrables après réception. Les frais de retour sont à votre charge.</p></div>
<div><h3>Et s’il arrive abîmé ?</h3><p>Envoyez une photo sur WhatsApp. Une personne de l’équipe vous répond.</p></div></div>""")
    with st.container(key="sec_garanties"):
        ui.html('<div class="ds-garanties">' + "".join(
            f'<div>{ui.icone(i, 72)}<span class="ds-cap">{t}</span></div>' for i, t in (
                ("recherche", "Échantillon testé"), ("bulle", "Commande confirmée"), ("camion", "Colis suivi"),
                ("billet", "Paiement au livreur"), ("retour", "Retour sous 10 jours ouvrables"))) + "</div>")


def vedette(demo, p):
    nom = ui.e(p.nom)
    epuise = demo.quantite_max(p.ref) < 1
    with st.container(key="sec_vedette"):
        g, m, d = st.columns([1, 1.15, 1] if p.ref == VEDETTE else [1, 1.5, 1], vertical_alignment="center", gap="medium")
        with g, st.container(key="vedette_gauche"):
            ui.html(f'<h1 class="ds-geant ds-haut">{nom}</h1>')
            ui.html(f"<p>{ui.e(p.phrase)}</p>")
            st.button("Épuisé pour le moment" if epuise else "Commander", key="commander", type="primary",
                      disabled=epuise, on_click=aller, args=("commande",), kwargs=dict(article=p.ref))
            ui.html('<span class="ds-cap">Vous payez à la livraison</span>')
        with m:
            if p.ref == VEDETTE:
                ui.html(f'<img class="ds-photo" src="{ui.fichier("porte_manteau_garni.webp")}" alt="{nom} garni d’un manteau, d’un chapeau, d’une plante, d’un sac et d’une écharpe">')
            else:
                ui.html(f'<img class="ds-photo large" src="{ui.fichier(p.ref + ".webp")}" alt="{nom}">')
        with d, st.container(key="vedette_droite"):
            ui.html(f'<div class="ds-geant">{ui.tnd(p.prix)}</div><div>{ui.tnd(LIVRAISON)} de livraison</div>'
                    f'<div class="ds-gras">{ui.tnd(p.prix + LIVRAISON)} à remettre au livreur</div>')
            ui.html(disponibilite(demo, p.ref))
            ui.html('<span class="ds-cap">Grand Tunis</span>')


def grille(demo, choisi):
    autres = [p for r, p in demo.produits.items() if r != choisi and p.en_vente]
    if not autres:
        return
    with st.container(key="sec_grille"):
        ui.html("<h2>Aussi dans la boutique</h2>")
        for i, col in enumerate(st.columns(max(len(autres), 4), gap="medium")[:len(autres)]):
            p = autres[i]
            image = "porte_manteau_carte.webp" if p.ref == VEDETTE else p.ref + ".webp"
            epuise = demo.quantite_max(p.ref) < 1
            with col:
                ui.html(f'<div class="ds-carte{" off" if epuise else ""}"><img src="{ui.fichier(image)}" alt="">'
                        f'<h3>{ui.e(p.nom)}</h3><span>{ui.tnd(p.prix)}</span>{disponibilite(demo, p.ref)}</div>')
                st.button("Voir", key=f"voir_{p.ref}", on_click=aller, args=("boutique",), kwargs=dict(article=p.ref))


# ---------- formulaire ----------

def envoyer(demo, ref):
    s = st.session_state
    champs = [s.get(k, "").strip() for k in ("f_nom", "f_tel", "f_adresse")]
    if not all(champs):
        s.erreur = "Remplissez le nom, le téléphone et l’adresse pour continuer."
        return
    try:
        c = demo.commander(ref, int(s.get("f_quantite", 1)), champs[0], champs[1], s.f_zone, champs[2])
    except ActionImpossible as err:
        s.erreur = str(err)
        return
    aller("message", suivie=c.id)


def formulaire(demo, ref):
    p = demo.produits[ref]
    maxi = demo.quantite_max(ref) if p.en_vente else 0
    with st.container(key="sec_formulaire"):
        g, d = st.columns([1, 1.1], gap="large", vertical_alignment="center")
        with g:
            grande = ref == VEDETTE
            ui.html(f'<img class="ds-photo{"" if grande else " large"}" alt="{ui.e(p.nom)}" '
                    f'src="{ui.fichier("porte_manteau_garni.webp" if grande else ref + ".webp")}">')
        with d:
            ui.html('<h1 class="ds-haut">Votre commande</h1>')
            if maxi < 1:
                ui.html("<p>Cet article vient d’être épuisé. Choisissez-en un autre dans la boutique.</p>")
                st.button("Retour à la boutique", key="retour_epuise", on_click=aller, args=("boutique",))
                return
            a, b = st.columns(2)
            a.text_input("Nom", "Client test", key="f_nom")
            b.text_input("Téléphone, pour WhatsApp", "00 000 000", key="f_tel")
            a, b = st.columns(2)
            a.selectbox("Gouvernorat", ZONES, key="f_zone")
            b.text_input("Adresse", "1, rue de la Démonstration", key="f_adresse")
            q = st.number_input("Quantité", 1, maxi, 1, key="f_quantite", width=200)
            ui.html(ui.lignes_prix([(f"{q} × {ui.e(p.nom.lower())}", ui.tnd(p.prix * q)),
                                    ("Livraison", ui.tnd(LIVRAISON)),
                                    ("À remettre au livreur", ui.tnd(p.prix * q + LIVRAISON))]))
            if st.session_state.get("erreur"):
                ui.html(f'<div role="alert" class="ds-neg ds-gras">{ui.e(st.session_state.erreur)}</div>')
            with st.container(horizontal=True):
                st.button("Envoyer la commande", key="envoyer", type="primary", on_click=envoyer, args=(demo, ref))
                st.button("Retour", key="retour", on_click=aller, args=("boutique",))


# ---------- message de confirmation ----------

def repondre(demo, id_, oui):
    try:
        demo.confirmer(id_) if oui else demo.annuler(id_)
    except ActionImpossible as err:
        st.toast(str(err))
    aller("suivi", suivie=id_)


def message(demo, c):
    p = demo.produits[c.ref]
    with st.container(key="sec_message"):
        g, d = st.columns([1.1, 1], gap="large", vertical_alignment="center")
        with g:
            ui.html(f'<h1 class="ds-haut">Commande {c.id}<br>reçue</h1>')
            ui.html('<p style="font-size:20px;max-width:480px">Répondez au message WhatsApp pour la confirmer. '
                    "Le fournisseur ne voit rien tant que vous n’avez pas dit oui.</p>")
            ui.html(f'<div style="display:flex;gap:28px;padding-top:12px">{ui.icone("carton", 84)}'
                    f'{ui.icone("bulle", 84)}{ui.icone("lieu", 84)}</div>')
        with d, st.container(key="telephone"):
            ui.html(f'<div class="ds-encoche"></div><img src="{ui.fichier("logo_encre.svg")}" alt="DropSmart" '
                    'style="height:36px;width:146px;display:block">')
            ui.html(f'<div class="ds-bulle">Bonjour {ui.e(c.client)}, ici DropSmart.<br>Commande {c.id} : '
                    f'<b>{c.quantite} × {ui.e(p.nom.lower())}</b><br>Livraison à {ui.e(c.zone)}<br>Total : '
                    f"<b>{ui.tnd(demo.total(c))}</b>, à payer au livreur.<br><br>On prépare votre colis ?</div>")
            st.button("Oui, je confirme", key="confirmer", type="primary", width="stretch", on_click=repondre, args=(demo, c.id, True))
            st.button("Annuler", key="annuler", width="stretch", on_click=repondre, args=(demo, c.id, False))
            ui.html('<div class="ds-gris" style="font-size:15px;text-align:center">Message simulé</div>')


# ---------- suivi ----------

TEXTES = {
    "recue": ("Nous attendons votre réponse", "Confirmez la commande sur WhatsApp pour que le colis parte."),
    "confirmee": ("Commande confirmée", "Nous demandons le produit au fournisseur."),
    "affectee": ("Votre colis se prépare", "Un fournisseur a accepté la commande. Le livreur passera le prendre."),
    "bloquee": ("Nous vérifions la disponibilité", "Une personne de l’équipe va vous appeler."),
    "expediee": ("Votre colis est en route", "Préparez {total}. Le livreur vous appellera avant de passer."),
    "livree": ("Colis reçu et payé", "Vous avez 10 jours ouvrables pour changer d’avis."),
    "refusee": ("Colis refusé", "Vous n’avez rien à payer. Dites-nous pourquoi, cela nous aide à corriger."),
    "annulee": ("Commande annulée", "Rien ne sera expédié et vous n’avez rien à payer."),
}


def suivi(demo, c):
    p = demo.produits[c.ref]
    titre, texte = TEXTES[c.statut]
    niveau = {"recue": 0, "confirmee": 1, "bloquee": 1, "affectee": 2, "expediee": 3, "livree": 4, "refusee": 4,
              "annulee": 1}[c.statut]
    if c.statut == "annulee":
        etapes = [("Commande envoyée", "recue"), ("Commande annulée", "annulee")]
    else:
        etapes = [("Commande envoyée", "recue"), ("Commande confirmée", "confirmee"), ("Colis en préparation", "affectee"),
                  ("Colis en livraison", "expediee"),
                  ("Colis refusé", "refusee") if c.statut == "refusee" else ("Livré et payé", "livree")]
    lignes = ""
    for i, (nom, cle) in enumerate(etapes):
        termine = c.statut == "livree" and i == 4
        classe = "stop" if cle == c.statut and cle in ("refusee", "annulee") else (
            "fait" if i < niveau or termine else "ici" if i == niveau else "")
        quand = f"<small>{ui.heure(c.etapes[cle])}</small>" if cle in c.etapes and i <= niveau else ""
        lignes += f'<div class="{classe}">{nom}{quand}</div>'
    with st.container(key="sec_suivi"):
        g, d = st.columns([1, 1.25], gap="large", vertical_alignment="center")
        with g:
            grande = c.ref == VEDETTE
            ui.html(f'<img class="ds-photo{"" if grande else " large"}" alt="{ui.e(p.nom)}" '
                    f'src="{ui.fichier("porte_manteau_garni.webp" if grande else c.ref + ".webp")}">')
        with d:
            ui.html(f'<span class="ds-cap">Commande {c.id}</span>')
            ui.html(f"<h1>{titre}</h1>")
            ui.html(f'<p style="font-size:20px;max-width:520px">{texte.format(total=ui.tnd(demo.total(c)))}</p>')
            ui.html(f'<div class="ds-suivi" style="padding-top:8px">{lignes}</div>')
            du = ("Payé" if c.statut == "livree" else "Rien" if c.statut in ("refusee", "annulee")
                  else ui.tnd(demo.total(c)))
            ui.html(ui.lignes_prix([(f"{c.quantite} × {ui.e(p.nom.lower())}", ui.e(c.zone)),
                                    ("À remettre au livreur", du)]))
            with st.container(horizontal=True):
                if c.statut == "recue":
                    st.button("Répondre au message", key="repondre", type="primary", on_click=aller, args=("message",))
                st.button("Nouvelle commande", key="nouvelle", on_click=aller, args=("boutique",))
    autres = [x for x in demo.commandes if x.demo]
    if len(autres) > 1:
        with st.container(key="sec_mes_commandes"):
            ui.html("<h2>Mes commandes</h2>")
            with st.container(key="liste_actions"):
                for x in autres:
                    with st.container(key=f"act_{x.id}", horizontal=True):
                        ui.html(f'<div class="ds-ligne">{ui.article(demo.produits[x.ref], f"{x.id}, quantité {x.quantite}")}'
                                f"{ui.statut_commande(x)}</div>")
                        if x.id != c.id:
                            st.button("Suivre", key=f"suivre_{x.id}", on_click=aller, args=("suivi",),
                                      kwargs=dict(suivie=x.id))
