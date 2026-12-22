"""Habillage commun : couleurs, police, icônes, tableaux. Aucun calcul ici."""
import base64
from functools import lru_cache
from html import escape
from pathlib import Path

import streamlit as st

from coeur.etat import STATUTS, maintenant

DOSSIER = Path(__file__).parent / "assets"
VERT, ENCRE, AMBRE, PALE, BRIQUE, FILET, GRIS = (
    "#0E5640", "#14261F", "#F0AC35", "#D3E4D8", "#9A3B1E", "#D5D8D3", "#56645D")

PASTILLES = {  # remplissage du petit cercle placé devant un statut
    "Reçue": AMBRE, "Confirmée": AMBRE, "En préparation": PALE, "En livraison": PALE,
    "Sans fournisseur": BRIQUE, "Livrée et payée": VERT, "Refusée": BRIQUE, "Annulée": "#FFFFFF",
    "En stock": VERT, "Stock bas": AMBRE, "Rupture": BRIQUE, "Retiré": "#FFFFFF", "Prix trop haut": "#FFFFFF",
}


@lru_cache
def fichier(nom):
    types = {".webp": "image/webp", ".svg": "image/svg+xml", ".woff2": "font/woff2"}
    chemin = DOSSIER / nom
    return f"data:{types[chemin.suffix]};base64,{base64.b64encode(chemin.read_bytes()).decode()}"


def html(code):
    st.html(code)


def e(texte):
    return escape(str(texte))


def tnd(montant, signe=False, decimales=None):
    """1 234,50 TND, à la française, avec un vrai signe moins."""
    if decimales is None:
        decimales = 0 if float(montant).is_integer() and not signe else 2
    n = f"{abs(montant):,.{decimales}f}".replace(",", "\u202f").replace(".", ",")
    s = "−" if montant < 0 else "+" if signe and montant > 0 else ""
    return f"{s}{n}\u00a0TND"


def heure(quand):
    t = maintenant()
    return f"{quand:%H:%M}" if quand.date() == t.date() else f"{quand:%d/%m}, {quand:%H:%M}"


def pastille(texte, fort=False):
    return (f'<span class="ds-etat{" ds-fort" if fort else ""}">'
            f'<i style="background:{PASTILLES.get(texte, "#FFFFFF")}"></i>{e(texte)}</span>')


def statut_commande(c):
    return pastille(STATUTS[c.statut])


def mini(ref):
    return f'<img class="ds-mini" src="{fichier(ref + "_mini.webp")}" alt="">'


def article(produit, sous_titre=""):
    s = f'<small>{e(sous_titre)}</small>' if sous_titre else ""
    return f'<span class="ds-article">{mini(produit.ref)}<span>{e(produit.nom)}{s}</span></span>'


def tableau(colonnes, lignes, cle=""):
    """colonnes : liste de (titre, classes). Classes : d = à droite, pc = masquée sur téléphone."""
    tete = "".join(f'<th scope="col" class="{c}">{t}</th>' for t, c in colonnes)
    corps = ""
    for ligne in lignes:
        classe, cellules = ligne if isinstance(ligne, tuple) else ("", ligne)
        corps += f'<tr class="{classe}">' + "".join(
            f'<td class="{c}">{v}</td>' for v, (_, c) in zip(cellules, colonnes)) + "</tr>"
    html(f'<div class="ds-table"><table><thead><tr>{tete}</tr></thead><tbody>{corps}</tbody></table></div>')


def lignes_prix(paires, fort=-1):
    return '<div class="ds-prix">' + "".join(
        f'<div{" class=ds-gras" if i == fort % len(paires) else ""}><span>{a}</span><span>{b}</span></div>'
        for i, (a, b) in enumerate(paires)) + "</div>"


ICONES = {
    "recherche": '<circle cx="27" cy="27" r="19" fill="#D3E4D8"/><path d="M41 41l17 17M18 27l7 7 12-13"/>',
    "bulle": '<path d="M8 10h48a4 4 0 0 1 4 4v27a4 4 0 0 1-4 4H29L17 56V45H8a4 4 0 0 1-4-4V14a4 4 0 0 1 4-4z" fill="#D3E4D8"/><path d="M21 27l8 8 15-16"/>',
    "camion": '<rect x="3" y="15" width="34" height="30" fill="#D3E4D8"/><path d="M37 24h12l11 12v9H37z" fill="#FFFFFF"/><path d="M42 29h6l5 7H42z" fill="#F0AC35"/><circle cx="15" cy="47" r="6" fill="#FFFFFF"/><circle cx="48" cy="47" r="6" fill="#FFFFFF"/><path d="M8 23h14M8 29h8"/>',
    "billet": '<rect x="6" y="22" width="52" height="30" rx="3" fill="#D3E4D8"/><circle cx="32" cy="37" r="8" fill="#F0AC35"/><path d="M13 30h4M47 44h4M12 15h40M18 9h28"/>',
    "retour": '<rect x="19" y="26" width="36" height="30" fill="#FFFFFF"/><rect x="32" y="26" width="10" height="11" fill="#F0AC35"/><path d="M11 33V17a7 7 0 0 1 7-7h30M5 26l6 7 6-7"/>',
    "carton": '<path d="M10 26l22 8 22-8v24l-22 9-22-9z" fill="#FFFFFF"/><path d="M10 26l22-8 22 8-22 8z" fill="#F0AC35"/><path d="M10 26L3 35l22 8 7-9zM54 26l7 9-22 8-7-9z" fill="#D3E4D8"/><path d="M32 34v25"/>',
    "barres": '<rect x="16" y="37" width="9" height="19" fill="#D3E4D8"/><rect x="30" y="27" width="9" height="29" fill="#D3E4D8"/><rect x="44" y="13" width="9" height="43" fill="#F0AC35"/><path d="M8 6v50h50"/>',
    "patere": '<path d="M12 54h40v6H12z" fill="#F0AC35"/><path d="M22 16v38M32 10v44M42 5v49M22 28h-9v-9M42 15h9V6M42 36h9v-9M32 23h-5v-7M20 34h24M20 44h24"/>',
    "lieu": '<path d="M32 59C20 44 13 35 13 24a19 19 0 0 1 38 0c0 11-7 20-19 35z" fill="#F0AC35"/><circle cx="32" cy="24" r="7" fill="#FFFFFF"/>',
}


def icone(nom, taille=56):
    epais = 126 / taille if taille < 80 else 1.7
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" fill="none" stroke="{ENCRE}" '
           f'stroke-width="{epais:.2f}" stroke-linecap="round" stroke-linejoin="round">{ICONES[nom]}</svg>')
    donnees = base64.b64encode(svg.encode()).decode()
    return (f'<img src="data:image/svg+xml;base64,{donnees}" alt="" '
            f'style="width:{taille}px;height:{taille}px;flex:none;display:block">')


def remonter():
    """Revient en haut de la page après un changement d'écran."""
    if st.session_state.pop("remonter", False):
        st.session_state.passages = st.session_state.get("passages", 0) + 1
    n = st.session_state.get("passages", 0)
    st.html(f"<script>/* {n} */document.querySelector('[data-testid=\"stMain\"]')?.scrollTo(0,0)</script>",
            unsafe_allow_javascript=True)


def style():
    html("<style>" + CSS.replace("@POLICE@", fichier("jost.woff2")) + "</style>")


CSS = """
@font-face{font-family:Jost;src:url(@POLICE@) format('woff2');font-weight:100 900;font-display:block}
.stApp{--v:#0E5640;--e:#14261F;--a:#F0AC35;--p:#D3E4D8;--b:#9A3B1E;--f:#D5D8D3;--g:#56645D;--m:clamp(18px,4vw,60px);background:#FFF;color:var(--e)}
.stApp,.stApp button,.stApp input,.stApp label,.stApp p,.stApp h1,.stApp h2,.stApp h3,.stApp li,.stApp textarea,.stApp [data-baseweb],[data-testid="stToast"],[data-testid="stPopoverBody"] *:not([data-testid="stIconMaterial"]){font-family:Jost,'Century Gothic',sans-serif}
.stApp{font-variant-numeric:tabular-nums}
[data-testid="stIconMaterial"]{font-family:'Material Symbols Rounded'!important}
[data-testid="stHeader"],[data-testid="stToolbar"],[data-testid="stDecoration"],footer{display:none!important}
[data-testid="stMainBlockContainer"]{padding:0!important;max-width:none!important}
[data-testid="stMainBlockContainer"]>[data-testid="stVerticalBlock"]{gap:0}
[data-testid="stHtml"]{font-size:18px;line-height:1.45;color:var(--e)}
.stApp h1,.stApp h2{font-weight:400;color:var(--e);margin:0;padding:0;letter-spacing:-.005em;text-wrap:balance}
.stApp h1{font-size:clamp(30px,3.1vw,46px);line-height:1.1}
.stApp h2{font-size:clamp(24px,2.1vw,31px);line-height:1.2}
.stApp h3{font-size:20px;font-weight:500;margin:0;padding:0;line-height:1.3;color:var(--e)}
.stApp p{margin:0}
[data-testid="stHtml"] p{font-size:inherit;line-height:inherit}
.ds-cap{font-size:15px;letter-spacing:.04em;text-transform:uppercase}
.ds-gris{color:var(--g)}
.stApp small{display:block;font-size:15px;color:var(--g);line-height:1.3}

/* boutons */
.stApp [data-testid^="stBaseButton-"],[data-testid="stPopoverBody"] [data-testid^="stBaseButton-"]{min-height:46px;padding:0 22px;border-radius:24px;border:1.5px solid var(--e);background:transparent;color:var(--e);box-shadow:none;white-space:nowrap}
.stApp [data-testid^="stBaseButton-"] p{font-size:16px;font-weight:500;letter-spacing:.02em}
.stApp [data-testid="stBaseButton-primary"]{background:var(--v);border-color:var(--v);color:#FFF}
.stApp [data-testid="stBaseButton-primary"]:hover{background:#0A3D2D;border-color:#0A3D2D;color:#FFF}
.stApp [data-testid="stBaseButton-secondary"]:hover{background:#F4F4F2;border-color:var(--e);color:var(--e)}
.stApp [data-testid^="stBaseButton-"]:disabled{border-color:var(--f);color:#7B8780;background:#F4F4F2;opacity:1}
.stApp button:focus-visible,.stApp input:focus-visible{outline:3px solid var(--a)!important;outline-offset:2px}

/* barre du haut */
[data-testid="stLayoutWrapper"]:has(>.st-key-barre){position:sticky;top:0;z-index:50}
.st-key-barre{background:var(--v);gap:0!important}
.st-key-barre [data-testid="stHtml"]{color:#FFF}
.st-key-barre_haut{gap:10px 28px!important;padding:10px var(--m)}
.st-key-barre_haut>*{flex:0 0 auto!important;width:auto!important;min-width:0!important}
.st-key-barre_haut>*:last-child{margin-left:auto}
.st-key-modes{gap:4px!important;border:1.5px solid #8FBFA6;border-radius:26px;padding:3px;width:auto!important}
.st-key-modes>*{width:auto!important}
.st-key-barre [data-testid^="stBaseButton-"],.st-key-outils button{border:0;color:#FFF;min-height:42px;background:transparent}
.st-key-modes [data-testid="stBaseButton-primary"],.st-key-modes [data-testid="stBaseButton-primary"]:hover{background:#FFF;color:var(--e)}
.st-key-modes [data-testid="stBaseButton-secondary"]:hover,.st-key-outils button:hover{background:#0A3D2D!important;color:#FFF}
.st-key-modes [data-testid^="stBaseButton-"] p{font-size:18px}
.st-key-outils{gap:0!important}
.st-key-outils button{border:0!important;color:#FFF!important;background:transparent;border-radius:24px;min-height:42px}
.st-key-outils button p{font-size:16px;font-weight:500}
.st-key-outils>*{width:auto!important}
.st-key-outils button{padding:0 12px!important}
.st-key-barre_logo{padding-right:12px}
.ds-logo{display:block;height:44px;width:178px}

/* parcours de la commande */
.st-key-parcours{background:#0A4A37;padding:9px var(--m);gap:8px 32px!important;align-items:center}
.st-key-parcours>*{min-width:0!important}
.st-key-parcours>*{flex:0 0 auto!important;width:auto!important}
.st-key-parcours>*:first-child{flex:1 1 520px!important;max-width:760px}
.st-key-parcours>*:nth-child(2){flex:1 1 260px!important}
.st-key-parcours [data-testid="stHtml"]{font-size:16px}
.st-key-parcours .stButton button{background:var(--a);color:var(--e);min-height:40px;padding:0 18px}
.st-key-parcours .stButton button:hover{background:#FFC04D;color:var(--e)}
.st-key-parcours .st-key-suite_refus button{background:transparent;color:#FFF;border:1.5px solid #8FBFA6}
.st-key-parcours .st-key-suite_refus button:hover{background:#0A3D2D;color:#FFF}
.ds-court{display:none}
.ds-trajet{display:flex;align-items:flex-start;max-width:760px}
.ds-trajet>div{flex:1;position:relative;padding-top:20px;font-size:15px;line-height:1.2;color:#B9D8C9}
.ds-trajet>div:last-child{flex:0 0 auto}
.ds-trajet>div::before{content:'';position:absolute;left:0;top:1px;width:13px;height:13px;box-sizing:border-box;border-radius:7px;border:2px solid #8FBFA6;background:#0A4A37;z-index:1}
.ds-trajet>div:not(:last-child)::after{content:'';position:absolute;left:13px;right:0;top:6.5px;height:2px;background:#5E9681}
.ds-trajet>.fait{color:#FFF}.ds-trajet>.fait::before{background:#FFF;border-color:#FFF}.ds-trajet>.fait:not(:last-child)::after{background:#FFF}
.ds-trajet>.ici{color:var(--a);font-weight:500}.ds-trajet>.ici::before{background:var(--a);border-color:var(--a)}

/* sections */
[class*="st-key-sec_"]{padding:clamp(24px,2.8vw,42px) var(--m);border-bottom:1px solid var(--f);gap:20px!important}
.ds-tete{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:6px 32px}

/* tableaux */
.ds-table{overflow-x:auto}
.ds-table table{width:100%;border-collapse:collapse;margin:0}
.ds-table th,.ds-table td{border:0;border-bottom:1px solid var(--f);padding:11px 16px 11px 0;text-align:left;vertical-align:middle;color:var(--e);font-size:17px}
.ds-table th{border-bottom:1.5px solid var(--e);font-weight:400;font-size:15px;letter-spacing:.04em;text-transform:uppercase;color:var(--g);white-space:nowrap}
.ds-table .d{text-align:right;padding-right:28px}
.ds-table td.n{white-space:nowrap}
.ds-table b,.ds-gras{font-weight:500}
.ds-table tr.suivie td:first-child{box-shadow:none}
.ds-table .nb{font-size:22px;font-weight:500}
.ds-table tr.off td{color:var(--g)}
.ds-article{display:flex;align-items:center;gap:14px;min-width:200px;line-height:1.25}
.ds-mini{width:52px;height:52px;object-fit:cover;flex:none;display:block}
.ds-etat{display:inline-flex;align-items:center;gap:9px;white-space:nowrap}
.ds-etat i{width:13px;height:13px;box-sizing:border-box;border-radius:7px;border:2px solid var(--e);flex:none}
.ds-neg{color:var(--b)}
.ds-prix>div{display:flex;justify-content:space-between;gap:20px;border-top:1px solid var(--f);padding:10px 0}
.ds-prix>.ds-gras{font-size:21px}

/* chiffres clés */
.ds-cles{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));border-top:1px solid var(--f);border-bottom:1px solid var(--f)}
.ds-cles>div{padding:16px 24px 16px 0}
.ds-cles>div+div{border-left:1px solid var(--f);padding-left:24px}
.ds-cles b{display:block;font-weight:400;font-size:clamp(34px,3.2vw,46px);line-height:1.1}
.ds-cles b em{font-style:normal;font-size:20px;padding-left:6px}

/* lignes d'action */
[class*="st-key-act_"]{border-top:1px solid var(--f);padding:12px 0;gap:10px 12px!important;align-items:center}
[class*="st-key-act_"]>[data-testid="stElementContainer"]:first-child{flex:1 1 440px!important;min-width:min(100%,300px)}
.st-key-liste_actions,.st-key-liste_demandes,.st-key-liste_colis{gap:0!important}
.ds-ligne{display:flex;flex-wrap:wrap;align-items:center;gap:6px 28px}
.ds-ligne>:first-child{flex:0 0 290px}
.st-key-act_entete_four{border-top:0!important;padding:0!important}
.st-key-act_entete_client{border-top:0!important;padding:6px var(--m)!important;min-height:52px;border-bottom:1px solid var(--f)}
.ds-vide{display:flex;align-items:center;gap:22px;border-top:1px solid var(--f);padding-top:18px}

/* onglets */
.stApp [data-baseweb="tab-list"],.stApp [role="tablist"]{gap:32px}
.stApp [role="tab"]{padding:0;height:46px;background:transparent}
.stApp [role="tab"] p{font-size:19px}
.stApp [role="tab"][aria-selected="true"] p{color:var(--e);font-weight:500}

/* champs */
.stApp [data-testid="stWidgetLabel"] p{font-size:15px;letter-spacing:.04em;text-transform:uppercase;color:var(--g)}
.stApp [data-baseweb="input"],.stApp [data-baseweb="base-input"],.stApp [data-baseweb="select"]>div,.stApp [data-testid="stNumberInputContainer"]{background:#FFF;border-radius:0}
.stApp input{font-size:18px!important;color:var(--e)}
.stApp [data-baseweb="select"]>div{font-size:18px}
.stApp [data-testid="stSelectbox"] [role="group"],.stApp [data-testid="stSelectbox"] [class*="st-emotion"]:has(>input),.stApp [data-testid="stTextInputRootElement"]{background:#FFF}

/* boutique */
.st-key-boutique_fond{background:#FAFAF9;gap:0!important}
.st-key-sec_vedette{padding-top:28px;padding-bottom:28px}
.ds-photo{display:block;margin:0 auto;width:auto;max-width:100%;height:clamp(420px,62vh,640px);object-fit:contain}
.ds-photo.large{height:auto;width:100%;max-height:560px;object-fit:cover}
.st-key-vedette_gauche,.st-key-vedette_droite{gap:22px!important}
.ds-geant{font-size:clamp(36px,3.7vw,54px);line-height:1.08;font-weight:400}
.ds-haut{text-transform:uppercase}
.st-key-vedette_droite [data-testid="stHtml"]{text-align:right}
.st-key-vedette_droite .ds-etat{justify-content:flex-end}
.ds-carte{display:flex;flex-direction:column;gap:6px}
.ds-carte img{width:100%;aspect-ratio:11/8;object-fit:cover;display:block;margin-bottom:6px}
.ds-carte.off img{filter:grayscale(1);opacity:.55}
.st-key-sec_grille [data-testid="stVerticalBlock"]{gap:12px}
.ds-moitie{display:grid;grid-template-columns:1fr 1fr;border-bottom:1px solid var(--f);background:#FFF}
.ds-moitie img{width:100%;height:clamp(340px,38vw,560px);object-fit:cover;display:block}
.ds-moitie>div{padding:clamp(28px,5vw,80px);display:flex;flex-direction:column;justify-content:space-between;gap:32px}
.ds-garanties{display:grid;grid-template-columns:repeat(5,1fr);gap:28px 20px;text-align:center}
.ds-garanties div{display:flex;flex-direction:column;align-items:center;gap:14px}
.ds-questions{display:grid;grid-template-columns:repeat(2,1fr);gap:26px 60px}

/* téléphone simulé */
.st-key-telephone{width:360px!important;max-width:100%;margin:0 auto;background:#FFF;border:2px solid var(--e);border-radius:38px;padding:20px 20px 22px;gap:14px!important}
.st-key-telephone .stButton,.st-key-telephone .stButton button{width:100%}
.ds-bulle{background:var(--p);border-radius:4px 18px 18px 18px;padding:15px 18px;font-size:17px}
.ds-bulle b{font-weight:500}
.ds-encoche{width:78px;height:6px;border-radius:3px;background:var(--e);margin:0 auto 14px}

/* suivi */
.ds-suivi{display:flex;flex-direction:column}
.ds-suivi>div{position:relative;padding:0 0 24px 34px;color:var(--g);min-height:26px}
.ds-suivi>div::before{content:'';position:absolute;left:0;top:5px;width:17px;height:17px;box-sizing:border-box;border-radius:9px;border:2px solid #9AA69F;background:#FFF;z-index:1}
.ds-suivi>div:not(:last-child)::after{content:'';position:absolute;left:7.5px;top:20px;bottom:-6px;width:2px;background:#C9CFC9}
.ds-suivi>.fait,.ds-suivi>.ici{color:var(--e)}
.ds-suivi>.fait::before{background:var(--v);border-color:var(--v)}.ds-suivi>.fait:not(:last-child)::after{background:var(--v)}
.ds-suivi>.ici{font-weight:500}.ds-suivi>.ici::before{background:var(--a);border-color:var(--e)}
.ds-suivi>.stop::before{background:var(--b);border-color:var(--b)}
.ds-suivi small{font-weight:400}

/* marge */
.ds-marges{position:relative;display:flex;flex-direction:column}
.ds-marge{display:grid;grid-template-columns:minmax(190px,1.1fr) minmax(220px,2.4fr) minmax(190px,1fr);gap:0 24px;align-items:center;border-top:1px solid var(--f)}
.ds-axe{position:relative;height:72px}
.ds-axe i{position:absolute;top:26px;height:20px;border-radius:0 4px 4px 0;background:var(--v)}
.ds-axe i.neg{background:var(--b);border-radius:4px 0 0 4px}
.ds-axe i.peu{background:var(--p);box-shadow:inset 0 0 0 1.5px var(--v)}
.ds-axe u{position:absolute;top:0;bottom:0;width:1.5px;background:var(--e)}
.ds-axe u.seuil{background:repeating-linear-gradient(var(--e) 0 5px,transparent 5px 10px)}
.ds-axe span{position:absolute;top:23px;white-space:nowrap;font-weight:500;background:linear-gradient(#FFF,#FFF) content-box}
.ds-axe.legende{height:34px}.ds-axe.legende span{top:4px;font-weight:400;font-size:15px;color:var(--g);transform:translateX(-50%)}

/* journal */
.ds-journal>div{display:grid;grid-template-columns:110px 130px 100px 1fr;gap:4px 16px;border-top:1px solid var(--f);padding:10px 0;font-size:17px}

/* bas de page */
.ds-bas{padding:18px var(--m) 30px;color:var(--g);font-size:16px}
[data-testid="stPopoverBody"] [data-testid="stHtml"]{font-size:17px}
[data-testid="stPopoverBody"]{width:400px!important;max-width:94vw;max-height:none!important}
[data-testid="stPopoverBody"] [data-testid="stVerticalBlock"]{gap:12px}
[data-testid="stPopoverBody"] [data-testid="stHtml"] p+p{margin-top:8px}

/* reste lisible si l'appareil est en mode sombre et que .streamlit/config.toml manque */
.stApp,[data-testid="stPopoverBody"],[role="listbox"],[data-baseweb="popover"],[data-testid="stToast"]{color-scheme:light}
[data-testid="stPopoverBody"],[data-testid="stToast"],[role="listbox"],[role="listbox"] [role="option"],div:has(>[role="listbox"]){background:#FFF!important;color:#14261F!important}
[data-testid="stPopoverBody"] [data-testid="stHtml"]{color:#14261F}
[role="listbox"] [role="option"] *{color:#14261F!important;font-family:Jost,sans-serif;font-size:17px}
[role="listbox"] [role="option"]:hover,[role="listbox"] [role="option"][data-focused],[role="listbox"] [role="option"][aria-selected="true"]{background:#EEF4EE!important}
.stApp [role="tab"] p{color:#14261F}
.stApp [role="tablist"] [data-baseweb="tab-highlight"],.stApp [role="tablist"] [class*="ndicator"]{background:var(--v)}
.stApp [data-testid="stNumberInputContainer"] button,.stApp [data-testid="stSelectbox"] button,.stApp [data-testid="stSelectbox"] svg,.stApp [data-testid="stExpander"] summary{color:#14261F}
.stApp [data-testid="stExpander"] details{background:#FFF;border-color:var(--f)}

@media (max-width:760px){
 .ds-logo{height:34px;width:138px}
 [data-testid="stLayoutWrapper"]:has(>.st-key-barre){position:static}
 .st-key-barre_haut{gap:8px 10px!important}
 .st-key-barre_haut>*:nth-child(1){order:1}.st-key-barre_haut>*:nth-child(3){order:2}.st-key-barre_haut>*:nth-child(2){order:3;flex:1 1 100%!important}
 .st-key-modes{width:100%!important;flex-wrap:nowrap!important}
 .st-key-modes>*{flex:1 1 auto!important}.st-key-modes button{width:100%;padding:0 2px!important}.st-key-modes [data-testid^="stBaseButton-"] p{font-size:16px;letter-spacing:0}
 .st-key-modes button *:has(>[data-testid="stIconMaterial"]):not(:has(p)),.st-key-modes [data-testid="stIconMaterial"]{display:none}
 .st-key-outils [data-testid="stMarkdownContainer"]{display:none}
 .st-key-act_entete_client>[data-testid="stElementContainer"]:first-child{flex:1 1 auto!important;min-width:0}
 .st-key-parcours{gap:8px!important}
 .ds-trajet>div{font-size:0;padding-top:0;height:16px}.ds-trajet>div.ici{font-size:0}
 .ds-court{display:inline!important;color:var(--a);font-weight:500}
 .ds-table .pc{display:none}
 .ds-table th,.ds-table td{padding-right:10px;font-size:16px}.ds-table .d{padding-right:10px}
 .ds-article{min-width:0;gap:10px}.ds-mini{width:42px;height:42px}
 .ds-cles{grid-template-columns:1fr 1fr}.ds-cles>div{padding:12px 12px 12px 0}.ds-cles>div+div{padding-left:14px}.ds-cles>div:nth-child(3){border-left:0;padding-left:0}.ds-cles>div:nth-child(n+3){border-top:1px solid var(--f)}
 .ds-ligne>:first-child{flex:1 1 100%}
 .ds-moitie,.ds-questions{grid-template-columns:1fr}.ds-garanties{grid-template-columns:1fr 1fr}
 .ds-photo{height:400px}
 .st-key-vedette_droite [data-testid="stHtml"]{text-align:left}.st-key-vedette_droite .ds-etat{justify-content:flex-start}
 .ds-marge{grid-template-columns:1fr;padding:10px 0 0}.ds-marge.legende{display:none}.ds-marge .ds-axe{margin:0 44px 0 20px;height:58px}.ds-marge .ds-axe i{top:19px}.ds-marge .ds-axe span{top:16px}
 .ds-journal>div{grid-template-columns:auto 1fr}.ds-journal>div>:last-child{grid-column:1/-1}
}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
"""
