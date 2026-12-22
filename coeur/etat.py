"""État partagé de la démonstration : articles, stocks, commandes, journal.

Les trois modes lisent et modifient le même objet Demo. Aucun écran ne change
un stock ou un statut directement : il appelle une des actions ci-dessous.

Stock :
    en stock    ce que le fournisseur a chez lui
    réservé     promis à des commandes confirmées, pas encore parties
    disponible  en stock moins réservé
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from threading import RLock

from . import calculs

TUNIS = timezone(timedelta(hours=1))
ECART_PRIX_MAX = 3.0   # un fournisseur plus cher de plus de 3 TND est écarté
STOCK_BAS = 3
QUANTITE_MAX = 3

STATUTS = {
    "recue": "Reçue",
    "confirmee": "Confirmée",
    "affectee": "En préparation",
    "bloquee": "Sans fournisseur",
    "expediee": "En livraison",
    "livree": "Livrée et payée",
    "refusee": "Refusée",
    "annulee": "Annulée",
}
TERMINEES = ("livree", "refusee", "annulee")


class ActionImpossible(Exception):
    """L'action ne correspond plus au statut ou au stock actuel."""


def maintenant():
    return datetime.now(TUNIS)


@dataclass
class Produit:
    ref: str
    nom: str
    prix: float           # TTC, payé par le client
    achat_ref: float      # TTC, prix d'achat de référence
    publicite: float      # par commande reçue
    phrase: str
    atouts: tuple
    recues: int = 0       # commandes déjà terminées avant la démonstration
    expediees: int = 0
    livrees: int = 0
    en_vente: bool = True


@dataclass
class Offre:
    ref: str
    fournisseur: str
    prix: float           # TTC, payé par DropSmart
    stock: int
    reserve: int = 0
    mouvement: str = ""
    mouvement_le: datetime = None

    @property
    def disponible(self):
        return self.stock - self.reserve


@dataclass
class Fournisseur:
    code: str
    delai: str
    delai_h: int
    acceptees: int
    refusees: int

    @property
    def nom(self):
        return f"Fournisseur {self.code}"

    @property
    def taux(self):
        return self.acceptees / max(1, self.acceptees + self.refusees)


@dataclass
class Commande:
    id: str
    ref: str
    quantite: int
    client: str
    telephone: str
    zone: str
    adresse: str
    statut: str
    creee: datetime
    fournisseur: str = None
    refus: list = field(default_factory=list)
    etapes: dict = field(default_factory=dict)
    motif: str = ""
    demo: bool = False       # passée pendant la démonstration
    comptee: bool = True     # s'ajoute à l'historique du produit une fois terminée


@dataclass
class Evenement:
    heure: datetime
    acteur: str
    commande: str
    texte: str
    fournisseur: str = None


class Demo:
    def __init__(self, produits, offres, fournisseurs, commandes, prochain):
        self.produits = {p.ref: p for p in produits}
        self.offres = {(o.ref, o.fournisseur): o for o in offres}
        self.fournisseurs = {f.code: f for f in fournisseurs}
        self.commandes = list(commandes)      # la plus récente en premier
        self.journal = []
        self.prochain = prochain
        self.version = 0
        self.verrou = RLock()
        self.vue_le = maintenant()

    # ---------- lecture ----------

    def commande(self, id_):
        return next((c for c in self.commandes if c.id == id_), None)

    def derniere_demo(self):
        return next((c for c in self.commandes if c.demo), None)

    def prix_accepte(self, offre):
        return offre.prix <= self.produits[offre.ref].achat_ref + ECART_PRIX_MAX

    def offres_retenues(self, ref):
        return [o for (r, _), o in self.offres.items() if r == ref and self.prix_accepte(o)]

    def disponible(self, ref):
        """Unités disponibles chez les fournisseurs retenus."""
        return sum(o.disponible for o in self.offres_retenues(ref))

    def quantite_max(self, ref):
        """Un seul fournisseur par commande : la limite est le meilleur stock."""
        return min(QUANTITE_MAX, max((o.disponible for o in self.offres_retenues(ref)), default=0))

    @staticmethod
    def statut_stock(disponible):
        if disponible <= 0:
            return "Rupture"
        return "Stock bas" if disponible <= STOCK_BAS else "En stock"

    def statut_article(self, ref):
        if not self.produits[ref].en_vente:
            return "Retiré"
        return self.statut_stock(self.disponible(ref))

    def statut_offre(self, offre):
        if not self.produits[offre.ref].en_vente:
            return "Retiré"
        if not self.prix_accepte(offre):
            return "Prix trop haut"
        return self.statut_stock(offre.disponible)

    def total(self, c):
        return self.produits[c.ref].prix * c.quantite + calculs.LIVRAISON

    def prix_achat(self, c):
        if c.fournisseur:
            return self.offres[(c.ref, c.fournisseur)].prix
        return self.produits[c.ref].achat_ref

    def resultat(self, c):
        p = self.produits[c.ref]
        return calculs.resultat_commande(c.statut, p.prix, self.prix_achat(c), p.publicite, c.quantite)

    def bilan(self, ref):
        """Historique du produit plus les commandes terminées pendant la démonstration."""
        p = self.produits[ref]
        rec, exp, liv = p.recues, p.expediees, p.livrees
        total = calculs.resultat_historique(p.prix, p.achat_ref, rec, exp, liv, p.publicite)
        for c in self.commandes:
            if c.ref == ref and c.comptee and c.statut in TERMINEES:
                rec += 1
                exp += c.statut != "annulee"
                liv += c.statut == "livree"
                total += self.resultat(c)
        marge = total / liv if liv else None
        return dict(recues=rec, expediees=exp, livrees=liv, refusees=exp - liv, total=total,
                    marge=marge, verdict=calculs.verdict(marge, exp))

    def marge_moyenne(self):
        b = [self.bilan(r) for r in self.produits]
        livrees = sum(x["livrees"] for x in b)
        return sum(x["total"] for x in b) / livrees if livrees else 0.0

    # ---------- écriture ----------

    def _noter(self, acteur, commande, texte, fournisseur=None):
        self.journal.insert(0, Evenement(maintenant(), acteur, commande, texte, fournisseur))
        self.version += 1

    def _bouger(self, offre, texte):
        offre.mouvement, offre.mouvement_le = texte, maintenant()

    def _changer(self, c, statut):
        c.statut = statut
        c.etapes[statut] = maintenant()

    def _exiger(self, id_, *statuts):
        c = self.commande(id_)
        if c is None or c.statut not in statuts:
            raise ActionImpossible("Cette commande a déjà changé d’état. L’écran est à jour.")
        return c

    def commander(self, ref, quantite, client, telephone, zone, adresse):
        with self.verrou:
            if not self.produits[ref].en_vente or quantite < 1 or quantite > self.quantite_max(ref):
                raise ActionImpossible("Cet article n’est plus disponible dans cette quantité.")
            c = Commande(f"DS-{self.prochain:04d}", ref, quantite, client, telephone, zone, adresse,
                         "recue", maintenant(), demo=True)
            c.etapes["recue"] = c.creee
            self.prochain += 1
            self.commandes.insert(0, c)
            self._noter("Client", c.id, f"Commande de {quantite} × {self.produits[ref].nom.lower()}. "
                                        "Rien n’est réservé avant la confirmation.")
            return c

    def confirmer(self, id_, acteur="Client"):
        with self.verrou:
            c = self._exiger(id_, "recue")
            self._changer(c, "confirmee")
            self._affecter(c, acteur, "Commande confirmée")
            return c

    def _affecter(self, c, acteur, debut):
        """Choisit le fournisseur : prix accepté, stock suffisant, taux d'acceptation, délai."""
        candidats = [o for o in self.offres_retenues(c.ref)
                     if o.fournisseur not in c.refus and o.disponible >= c.quantite]
        candidats.sort(key=lambda o: (-self.fournisseurs[o.fournisseur].taux,
                                      self.fournisseurs[o.fournisseur].delai_h))
        if not candidats:
            c.fournisseur = None
            self._changer(c, "bloquee")
            self._noter(acteur, c.id, f"{debut}. Aucun fournisseur ne peut servir : l’équipe décide.")
            return
        o = candidats[0]
        avant = o.disponible
        o.reserve += c.quantite
        c.fournisseur, c.statut = o.fournisseur, "confirmee"
        c.etapes.setdefault("confirmee", maintenant())
        self._bouger(o, f"{c.quantite} réservé{'s' if c.quantite > 1 else ''}, {c.id}")
        self._noter(acteur, c.id, f"{debut}. Demande envoyée au fournisseur {o.fournisseur}, "
                                  f"disponible {avant} → {o.disponible}.", o.fournisseur)

    def _liberer(self, c):
        o = self.offres[(c.ref, c.fournisseur)]
        o.reserve -= c.quantite
        self._bouger(o, f"{c.quantite} libéré{'s' if c.quantite > 1 else ''}, {c.id}")
        return o

    def annuler(self, id_, motif="Annulée par le client", acteur="Client"):
        with self.verrou:
            c = self._exiger(id_, "recue", "bloquee")
            c.motif = motif
            self._changer(c, "annulee")
            self._noter(acteur, c.id, f"Commande annulée : {motif[0].lower()}{motif[1:]}.")
            return c

    def accepter(self, id_):
        with self.verrou:
            c = self._exiger(id_, "confirmee")
            self.fournisseurs[c.fournisseur].acceptees += 1
            self._changer(c, "affectee")
            self._noter("Fournisseur", c.id, f"Le fournisseur {c.fournisseur} accepte et prépare le colis.",
                        c.fournisseur)
            return c

    def refuser(self, id_):
        """Le fournisseur refuse : la demande passe au suivant."""
        with self.verrou:
            c = self._exiger(id_, "confirmee")
            code = c.fournisseur
            self.fournisseurs[code].refusees += 1
            self._liberer(c)
            c.refus.append(code)
            self._noter("Fournisseur", c.id, f"Le fournisseur {code} refuse, la réservation est libérée.", code)
            self._affecter(c, "Pilotage", "Relais automatique")
            return c

    def chercher_fournisseur(self, id_):
        """Décision de l'équipe : proposer à nouveau une commande bloquée."""
        with self.verrou:
            c = self._exiger(id_, "bloquee")
            c.refus = []
            self._affecter(c, "Pilotage", "Nouvelle recherche")
            return c

    def expedier(self, id_):
        with self.verrou:
            c = self._exiger(id_, "affectee")
            o = self.offres[(c.ref, c.fournisseur)]
            avant = o.stock
            o.stock -= c.quantite
            o.reserve -= c.quantite
            self._bouger(o, f"{c.quantite} parti{'s' if c.quantite > 1 else ''}, {c.id}")
            self._changer(c, "expediee")
            self._noter("Fournisseur", c.id, f"Colis remis au livreur, stock du fournisseur {c.fournisseur} "
                                             f"{avant} → {o.stock}.", c.fournisseur)
            return c

    def livrer(self, id_):
        with self.verrou:
            c = self._exiger(id_, "expediee")
            self._changer(c, "livree")
            self._noter("Pilotage", c.id, "Livrée et payée. Le résultat s’ajoute à la marge du produit.",
                        c.fournisseur)
            return c

    def refuser_colis(self, id_, motif="Refusé à la livraison"):
        with self.verrou:
            c = self._exiger(id_, "expediee")
            o = self.offres[(c.ref, c.fournisseur)]
            avant = o.stock
            o.stock += c.quantite
            c.motif = motif
            self._bouger(o, f"{c.quantite} revenu{'s' if c.quantite > 1 else ''}, {c.id}")
            self._changer(c, "refusee")
            self._noter("Pilotage", c.id, f"Colis refusé, il retourne chez le fournisseur {c.fournisseur} : "
                                          f"stock {avant} → {o.stock}.", c.fournisseur)
            return c

    def regler_stock(self, ref, code, stock):
        with self.verrou:
            o = self.offres[(ref, code)]
            if stock < o.reserve:
                raise ActionImpossible(f"{o.reserve} unités sont déjà réservées : le stock ne peut pas être inférieur.")
            if stock == o.stock:
                return o
            avant, o.stock = o.stock, stock
            self._bouger(o, f"Stock déclaré : {stock}")
            self._noter("Fournisseur", "", f"{self.produits[ref].nom} : le fournisseur {code} déclare "
                                           f"{stock} en stock, contre {avant} avant.", code)
            return o

    def mettre_en_vente(self, ref, oui):
        with self.verrou:
            p = self.produits[ref]
            if p.en_vente != oui:
                p.en_vente = oui
                self._noter("Pilotage", "", f"{p.nom} : {'remis en vente' if oui else 'retiré de la boutique'}.")
            return p
