import datetime
import random
import hashlib
import json
import tkinter as tk

from Grille.elo import maj_elo, maj_elo_duel, noter_progres, txt, difficulte_mini, TAILLE_HITORI
from Grille.historique import charger
from GUI.animations import retour_menu
from GUI.boutons import Pastille
from GUI.decorations import creer_cadre
from GUI.multi import Multi, rang_txt
from Grille.historique import enregistrer_partie
from Grille.sauvegarde import (sauvegarder, charger_sauvegardes, maj_record, supprimer_sauvegardes,
                               compter_parties_terminees, mettre_a_jour_stats)

REGLE = ("Hitori : noircis des cases pour qu'aucun chiffre ne se répète dans une ligne ou une colonne. "
         "Deux cases noires ne se touchent jamais par un côté, et les cases blanches restent toutes reliées.")
TAG = "hitori"


def voisines(n, i):
    r, c = divmod(i, n)
    return [x for x, ok in ((i - n, r > 0), (i + n, r < n - 1), (i - 1, c > 0), (i + 1, c < n - 1)) if ok]


def reliees(n, noires):
    blanches = [i for i in range(n * n) if i not in noires]
    vus, pile = {blanches[0]}, [blanches[0]]
    while pile:
        for j in voisines(n, pile.pop()):
            if j not in noires and j not in vus:
                vus.add(j)
                pile.append(j)
    return len(vus) == len(blanches)


def isolees(n, noires):
    """Cases blanches coupées du plus grand groupe blanc (interdit par les règles)."""
    reste, groupes = set(range(n * n)) - set(noires), []
    while reste:
        groupe, pile = set(), [reste.pop()]
        while pile:
            i = pile.pop()
            groupe.add(i)
            for j in voisines(n, i):
                if j in reste:
                    reste.remove(j)
                    pile.append(j)
        groupes.append(groupe)
    groupes.sort(key=len, reverse=True)
    return set().union(*groupes[1:])


def generer_hitori(n=6):
    """Carré latin mélangé, quelques cases noires dont le chiffre copie une case blanche de leur ligne/colonne.
    Renvoie (grille, cases noires de la solution)."""
    ordre = lambda: random.sample(range(n), n)
    lignes, cols, symboles = ordre(), ordre(), ordre()
    g = [[symboles[(lignes[r] + cols[c]) % n] + 1 for c in range(n)] for r in range(n)]
    noires = set()
    for i in random.sample(range(n * n), n * n):
        if len(noires) >= n * n // 5:
            break
        if not any(j in noires for j in voisines(n, i)) and reliees(n, noires | {i}):
            noires.add(i)
    for i in noires:
        r, c = divmod(i, n)
        copies = [g[r][k] for k in range(n) if r * n + k not in noires and k != c]
        copies += [g[k][c] for k in range(n) if k * n + c not in noires and k != r]
        g[r][c] = random.choice(copies)
    return g, noires


class Hitori(Multi):
    TAG = TAG

    def __init__(self, canvas, n=6, dif=None, sauv=None, duo=None, adversaires=None, mon_id=0, partie=None, motif=None):
        self.motif = motif or ((sauv or {}).get("extra") or {}).get("motif")
        cv = self.cv = canvas
        self.duo, self.mon_id = duo, mon_id
        self.adv = {k: {"nom": nom, "n": 0, "present": True, "temps": None} for k, nom in (adversaires or {}).items()}
        self.mon_temps, self.mon_n, self.final_montre, self.signature = None, 0, False, None
        self.dif, self.record, self.origine, self.source = dif, None, None, None
        self.noires, self.aides, self.pile, self.refaire = set(), set(), [], []
        self.fini, self.temps, self.erreurs, self.joue, self.modal, self.verif = False, 0, 0, 0, None, True
        releve = False  # difficulté augmentée à cause du niveau
        if sauv:
            ex = sauv.get("extra") or {}
            self.n = len(sauv["grille_actuelle"])
            self.val = [v for ligne in sauv["grille_actuelle"] for v in ligne]
            self.sol, self.dif = set(ex.get("sol", [])), sauv.get("difficulte")
            if sauv["statut"] == "terminee":
                self.origine = sauv["date"]
            else:
                self.source, self.origine = sauv["date"], ex.get("origine")
                self.noires, self.aides, self.temps = set(ex.get("noires", [])), set(ex.get("aides", [])), sauv.get("temps", 0)
        elif partie:  # grille reçue de l'hôte (jeu en ligne)
            self.n, self.sol = len(partie[0]), set(partie[1])
            self.val = [v for ligne in partie[0] for v in ligne]
        else:
            if dif is not None and dif < difficulte_mini():
                self.dif, releve = difficulte_mini(), True
                n = TAILLE_HITORI[self.dif]
            self.n = n
            g, self.sol = generer_hitori(n)
            self.val = [v for ligne in g for v in ligne]
        if self.origine:
            self.record = next((s["temps"] for s in charger_sauvegardes()
                                if s["date"] == self.origine and s["statut"] == "terminee"), None)
        n = self.n
        self.total = len(self.sol)
        t = self.t = 80 if n <= 6 else 68
        x0, y0 = (1280 - n * t) // 2, (720 - n * t) // 2
        self.rects, self.textes = [], []
        for i in range(n * n):
            x, y = x0 + i % n * t, y0 + i // n * t
            r = cv.create_rectangle(x, y, x + t, y + t, fill="#ffffff", outline="#000000", width=2, tags=TAG)
            s = cv.create_text(x + t // 2, y + t // 2, text=self.val[i], font=("Century", 26), tags=TAG)
            for item in (r, s):
                cv.tag_bind(item, "<Button-1>", lambda e, i=i: self.cliquer(i))
            self.rects.append(r)
            self.textes.append(s)
        self.horloge = cv.create_text(640, 24, font=("Century", 20), tags=TAG)
        self.message = cv.create_text(1140, 80, anchor=tk.N, font=("Bell MT", 14, "bold"), width=240, tags=TAG)
        cv.create_text(620 if self.duo else 640, 672, text=REGLE, width=700 if self.duo else 900, font=("Century", 12), tags=TAG)
        if releve:
            nom = {2: "Moyen", 3: "Difficile", 4: "Très difficile"}[self.dif]
            cv.itemconfig(self.message, text=f"Difficulté ajustée à ton niveau : {nom}")
        if self.record is not None:
            cv.create_text(1130, 70, text=f"Meilleur temps : {self.record // 60:02d}:{self.record % 60:02d}",
                           font=("Century", 15, "bold"), tags=TAG)
        boutons = [("Abandonner", self.retour)] if self.duo else [
            ("Aide", self.aide), ("Sauvegarder", self.sauver), ("Recommencer", self.recommencer), ("Retour", self.retour)]
        for k, (nom, action) in enumerate(boutons):
            Pastille(cv, (160, int(360 + 125 * (k - (len(boutons) - 1) / 2))), 200, 76, nom, lambda f=action: self.modal or f(),
                     police=("Cooper Black", 16), tags=(TAG,), epaisseur=2)
        agir = lambda f: (lambda: None if self.modal else f())
        def rond(x, symbole, action, info, **kw):
            return Pastille(cv, (x, 24), 40, 40, symbole, agir(action), style="ardoise", info=info, tags=(TAG,), **kw)
        rond(24, "↶", lambda: self.historique(self.pile, self.refaire), "Annuler (Ctrl+Z)")
        rond(74, "↷", lambda: self.historique(self.refaire, self.pile), "Rétablir (Ctrl+Y)")
        self.ic_verif = rond(1160, "✔", self.basculer_verif, "Vérification auto")
        self.ic_verif.actif = True
        self.ic_verif.peindre()
        rond(1208, "ℹ", self.regles, "Règles")

        def dessin(cx, cy, tag):
            for d in (-8, 3):
                cv.create_rectangle(cx + d, cy - 9, cx + d + 5, cy + 9, fill="#ffffff", outline="#ffffff", tags=tag)
        Pastille(cv, (1256, 24), 40, 40, " ", lambda: self.pause(), style="ardoise", info="Pause / reprendre (P)",
                 tags=(TAG,), dessin=dessin)
        cv.bind_all("<KeyPress>", self.touche)
        fenetre = cv.winfo_toplevel()
        fenetre.protocol("WM_DELETE_WINDOW", lambda: (self.quitter(), fenetre.destroy()))
        if self.duo:
            self.maj_tableau()
            self.creer_chat()
            self.ecouter()
        self.peindre()
        self.chrono()

    def pal(self):
        return {"case": "#ffffff", "verr": "#F0F0F0", "texte": "#000000", "trait": "#000000", "fond": self.cv["bg"]}

    # ---------- règles ----------
    def fautes(self):
        n, faux = self.n, set()
        for i in self.noires:
            voisines_noires = [j for j in voisines(n, i) if j in self.noires]
            if voisines_noires:
                faux |= {i, *voisines_noires}
        for serie in [[r * n + c for c in range(n)] for r in range(n)] + [[r * n + c for r in range(n)] for c in range(n)]:
            blancs = [i for i in serie if i not in self.noires]
            faux |= {i for i in blancs if sum(self.val[j] == self.val[i] for j in blancs) > 1}
        return faux

    def fautes_vue(self):
        """Erreurs visibles : cases noires collées, ou noircir un chiffre sans doublon dans sa ligne et sa colonne."""
        n, faux = self.n, set()
        for i in self.noires:
            r, c = divmod(i, n)
            doublon = any(self.val[r * n + k] == self.val[i] for k in range(n) if k != c) or \
                any(self.val[k * n + c] == self.val[i] for k in range(n) if k != r)
            if not doublon or any(j in self.noires for j in voisines(n, i)):
                faux.add(i)
        return faux

    def peindre(self):
        faux = self.fautes_vue() if self.verif else set()
        seules = isolees(self.n, self.noires) if self.verif and not self.fini else set()
        for i, (r, s) in enumerate(zip(self.rects, self.textes)):
            noire = i in self.noires
            self.cv.itemconfig(r, fill="#2b2b2b" if noire else "#bbebbb" if self.fini else "#F5B7B1" if i in seules else "#ffffff",
                               outline="#2ECC71" if i in self.aides else "#E05555" if i in seules or noire and i in faux else "#000000",
                               width=4 if i in self.aides else 2)
            self.cv.itemconfig(s, fill="#777777" if noire else "#000000")

    # ---------- actions ----------
    def etat(self):
        return set(self.noires), set(self.aides)

    def historique(self, source, cible):
        if self.fini or not source:
            return
        cible.append(self.etat())
        self.noires, self.aides = source.pop()
        self.apres_coup()

    def cliquer(self, i):
        self.cv.focus_set()  # reprend le clavier si on écrivait dans le chat
        if self.fini or self.modal or i in self.aides:
            return
        self.pile.append(self.etat())
        self.refaire.clear()
        avant = isolees(self.n, self.noires)
        self.noires ^= {i}
        if i in self.noires and (i in self.fautes_vue() or isolees(self.n, self.noires) - avant):
            self.erreurs += 1
            mettre_a_jour_stats("erreur")
        self.apres_coup()

    def apres_coup(self):
        if self.duo:
            self.mon_n = len(self.noires & self.sol)
            self.duo.envoyer({"type": "prog", "n": self.mon_n})
            self.maj_tableau()
        if self.verif and isolees(self.n, self.noires):
            self.cv.itemconfig(self.message, text="Faute : des cases blanches sont isolées !")
        elif "isolées" in self.cv.itemcget(self.message, "text"):
            self.cv.itemconfig(self.message, text="")
        if not self.fautes() and reliees(self.n, self.noires):
            self.victoire()
        self.peindre()

    def aide(self):
        """Corrige une case : d'abord une case noircie à tort, sinon une case noire de la solution."""
        if self.fini or self.duo:  # pas d'aide en duo
            return
        mauvaises = [i for i in self.noires - self.sol if i not in self.aides]
        manquantes = [i for i in self.sol - self.noires if i not in self.aides]
        cibles = mauvaises or manquantes
        if not cibles:
            self.cv.itemconfig(self.message, text="Pas d'aide disponible")
            return
        self.pile.append(self.etat())
        i = random.choice(cibles)
        self.noires ^= {i}
        self.aides.add(i)
        mettre_a_jour_stats("aide")
        self.apres_coup()

    def basculer_verif(self):
        self.verif = not self.verif
        self.ic_verif.actif = self.verif
        self.ic_verif.peindre()
        self.peindre()

    def touche(self, e):
        if e.widget is getattr(self, "chat_entree", None):  # on écrit dans le chat
            return
        k, ctrl = e.keysym.lower(), e.state & 4
        if self.modal:
            if e.keysym in ("Return", "Escape"):
                self.modal(e.keysym == "Return")
        elif ctrl and k in ("z", "y"):
            self.historique(*((self.pile, self.refaire) if k == "z" else (self.refaire, self.pile)))
        elif k == "p" and not ctrl:
            self.pause()
        elif k == "h" and not ctrl:
            self.aide()

    # ---------- fenêtres intégrées ----------
    def fenetre(self, titre, valider, texte_valider, saisie=False, cacher=False):
        cv = self.cv
        if cacher:
            a, b = cv.coords(self.rects[0]), cv.coords(self.rects[-1])
            cv.create_rectangle(a[0] - 2, a[1] - 2, b[2] + 2, b[3] + 2, fill=cv["bg"], width=3, tags="fenetre")
        creer_cadre(canvas=cv, coord=(430, 240), largeur=420, hauteur=240, couleur="#4373A3", rayon_coins=20, tag="fenetre")
        cv.create_text(640, 285, text=titre, fill="#ffffff", font=("Cooper Black", 20), tags="fenetre")
        entree = None
        if saisie:
            entree = tk.Entry(cv, justify="center", font=("Century", 16), relief="flat")
            cv.create_window(640, 345, window=entree, width=340, height=40, tags="fenetre")
            entree.focus_set()

        def fermer(ok):
            nom = entree.get() if entree else None
            cv.delete("fenetre", "pastille_fenetre")
            if entree:
                entree.destroy()
            cv.delete("infobulle")
            cv.focus_set()
            self.modal = None
            if ok:
                valider(nom) if saisie else valider()
        self.modal = fermer
        for x, texte, ok in ((455, texte_valider, True), (650, "Annuler", False)):
            Pastille(cv, (x + 87, 417), 175, 65, texte, lambda ok=ok: fermer(ok), style="bleu",
                     police=("Cooper Black", 16), tags=("pastille_fenetre",), epaisseur=2)

    def pause(self):
        if self.duo:
            return
        if self.modal and getattr(self, "en_pause", False):
            self.modal(False)
        elif not self.fini and not self.modal:
            self.en_pause = True
            self.fenetre("Pause", lambda: setattr(self, "en_pause", False), "Reprendre", cacher=True)

    def regles(self):
        if self.modal:
            return
        cv = self.cv
        creer_cadre(canvas=cv, coord=(400, 190), largeur=480, hauteur=300, couleur="#4373A3", rayon_coins=20, tag="fenetre")
        cv.create_text(640, 228, text="Règles - hitori", fill="#ffffff", font=("Cooper Black", 18), tags="fenetre")
        cv.create_text(640, 328, width=420, fill="#ffffff", font=("Century", 11), tags="fenetre",
                       text=REGLE + "\n\nRaccourcis : P pause · H aide\nCtrl+Z annuler · Ctrl+Y rétablir")

        def fermer(ok):
            cv.delete("fenetre", "pastille_fenetre")
            cv.delete("infobulle")
            self.modal = None
        self.modal = fermer
        Pastille(cv, (640, 447), 200, 55, "Fermer", lambda: fermer(True), style="bleu", police=("Cooper Black", 16),
                 tags=("pastille_fenetre",), epaisseur=2)

    def recommencer(self):
        def valider():
            self.noires, self.aides, self.pile, self.refaire = set(), set(), [], []
            self.fini, self.temps, self.erreurs = False, 0, 0
            self.cv.itemconfig(self.message, text="")
            self.peindre()
        self.fenetre("Effacer tes réponses ?", valider, "Recommencer")

    # ---------- sauvegardes et statistiques ----------
    def enregistrer(self, nom, statut):
        n, en_cours = self.n, statut == "en_cours"
        sauvegarder(nom=nom, grille_actuelle=[self.val[r * n:r * n + n] for r in range(n)], grille_complete=None,
                    cases_verr_indices=[], indices_cases_aide=sorted(self.aides) if en_cours else [],
                    temps=self.temps, date=datetime.datetime.now().strftime("%d/%m/%Y - %Hh %Mmin %Ss"),
                    type_grille="hitori", statut=statut, difficulte=self.dif,
                    extra={"motif": self.motif, "sol": sorted(self.sol), "noires": sorted(self.noires) if en_cours else [],
                           "aides": sorted(self.aides) if en_cours else [],
                           "origine": self.origine if en_cours else None})
        if en_cours:
            self.source = charger_sauvegardes()[0]["date"]

    def oublier_en_cours(self):
        if self.source:
            supprimer_sauvegardes(indices=[i for i, s in enumerate(charger_sauvegardes())
                                           if s["date"] == self.source and s["statut"] == "en_cours"])
            self.source = None

    def sauver(self):
        def valider(nom):
            self.oublier_en_cours()
            self.enregistrer(nom.strip() or "Aucun nom", "en_cours")
            self.cv.itemconfig(self.message, text="Partie sauvegardée")
            self.cv.after(2500, lambda: self.fini or self.cv.itemconfig(self.message, text=""))
        self.fenetre("Nom de la sauvegarde", valider, "Sauvegarder", saisie=True)

    def enregistrer_temps(self):
        if self.joue > 0:
            mettre_a_jour_stats("temps_total", quantite=self.joue)
            self.joue = 0

    def cle_grille(self, valeurs=None):
        """Identifiant d'une grille de Hitori : ses chiffres."""
        return hashlib.sha1(json.dumps(["hitori", self.val if valeurs is None else valeurs]).encode()).hexdigest()

    def deja_faite(self):
        """Cette grille a-t-elle déjà été terminée ?"""
        if self.origine:
            return True
        cle = self.cle_grille()
        if any(x.get("grille") == cle or (self.motif and x.get("motif") == self.motif) for x in charger()["parties"]):
            return True
        # parties terminées avant que l'historique ne retienne les grilles
        return any(s["statut"] == "terminee" and s["type"] == "hitori"
                   and cle == self.cle_grille([v for ligne in s["grille_actuelle"] for v in ligne])
                   for s in charger_sauvegardes())

    def victoire(self):
        self.fini = True
        t = self.temps
        recap = f"Grille terminée !\n{t // 60:02d}:{t % 60:02d} · {self.erreurs} erreur(s) · {len(self.aides)} aide(s)"
        if self.duo:
            self.mon_temps, self.mon_n = t, self.total
            self.duo.envoyer({"type": "fini", "temps": t})
            self.maj_tableau()
            k = [l["moi"] for l in self.lignes()[0]].index(True)
            recap = ("Tu gagnes le duo !" if k == 0 else f"Tu termines {rang_txt(k)} !") + "\n" + recap
            if self.duo.role == "hote" and any(a["temps"] is None and a["present"] for a in self.adv.values()):
                recap += "\nReste connecté : le classement se complète chez tout le monde."
        self.cv.itemconfig(self.message, text=recap)
        niveau = {1: "facile", 2: "moyen", 3: "difficile", 4: "tres_difficile"}.get(self.dif)
        mettre_a_jour_stats("termine", niveau)
        mettre_a_jour_stats("temps_termine", quantite=t)
        mettre_a_jour_stats("chronometrees")
        self.enregistrer_temps()
        cle, refaite = self.cle_grille(), self.deja_faite()
        # pas de Recordman au Hitori : trop facile
        nouveaux = enregistrer_partie("hitori", self.dif, t, self.erreurs, len(self.aides),
                                      motif=self.motif, grille=cle, refaite=refaite)
        if not refaite:
            if self.duo:  # en duel, seule la place compte
                e, d = maj_elo_duel([l["moi"] for l in self.lignes()[0]].index(True), self.erreurs)
            else:
                e, d = maj_elo(self.dif, t, self.erreurs, len(self.aides), "hitori")
            self.cv.itemconfig(self.message, text=self.cv.itemcget(self.message, "text") + f"\nElo {txt(e)} ({txt(d, True)})")
            if self.duo:
                self.duo.envoyer({"type": "elo", "elo": e})
        noter_progres()
        self.oublier_en_cours()
        if self.record is None:
            self.enregistrer(f"Partie terminée n°{compter_parties_terminees() + 1}", "terminee")
        elif t < self.record:
            self.record = t
            maj_record(date=self.origine, temps=t)
            self.cv.itemconfig(self.message, text="Nouveau record !\n" + self.cv.itemcget(self.message, "text"))
            self.clignoter()
        if nouveaux:
            self.cv.itemconfig(self.message, text=self.cv.itemcget(self.message, "text") + f"\n★ {len(nouveaux)} succès débloqué(s)")
        if self.duo:
            self.verifier_fin()

    def clignoter(self, etape=0):
        """Jaune clignotant à 1 Hz pendant 4 s quand le record est battu."""
        if not self.cv.find_withtag(self.horloge):
            return
        self.peindre()
        if etape < 8:
            if etape % 2 == 0:
                for r in self.rects:
                    self.cv.itemconfig(r, fill="#FFE600")
            self.cv.after(500, self.clignoter, etape + 1)

    def chrono(self):
        if not self.cv.find_withtag(self.horloge):
            return
        self.cv.itemconfig(self.horloge, text=f"{self.temps // 60:02d}:{self.temps % 60:02d}")
        if not self.fini and not self.modal:
            self.temps += 1
            self.joue += 1
        self.cv.after(1000, self.chrono)

    def quitter(self):
        if self.duo and not self.fini and any(a["present"] for a in self.adv.values()):
            self.fini = True
            maj_elo_duel(None, self.erreurs)  # abandon
        if self.duo:
            self.duo.fermer()
        self.enregistrer_temps()

    def retour(self):
        if getattr(self, "chat_entree", None):
            self.chat_entree.destroy()
        if self.duo:
            self.duo.envoyer({"type": "abandon"})
        self.quitter()
        self.cv.unbind_all("<KeyPress>")
        fenetre = self.cv.winfo_toplevel()
        fenetre.protocol("WM_DELETE_WINDOW", fenetre.destroy)
        self.cv.delete("infobulle")
        retour_menu(canvas=self.cv, tags_ou_ids=[TAG])
