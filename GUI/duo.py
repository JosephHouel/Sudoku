import random
import time
import tkinter as tk

from GUI import profils
from GUI.animations import retour_menu
from GUI.boutons import Pastille
from GUI.fenetre import LARGEUR_PIXEL_FENETRE, HAUTEUR_PIXEL_FENETRE
from GUI.hitori import Hitori, generer_hitori
from GUI.jeu import Jeu, generer
from Grille.reseau import Liaison, DUREE_CODE, RELAIS

MODES = ["sudoku", "windoku", "consécutif", "chaos", "kenken", "kakuro", "16x16", "diagonal", "killer", "hitori"]
DIFS = {1: "Facile", 2: "Moyen", 3: "Difficile", 4: "Très difficile"}
from GUI.presse_papiers import copier as copier_texte

TAG = "duo"


class PageDuo:
    """Jeu en ligne de 2 à 6 joueurs sur le même réseau : même grille pour tous, le premier qui termine gagne."""

    def __init__(self, canvas):
        cv = self.cv = canvas
        self.liaison, self.role, self.salle = None, None, {}
        self.mode_i, self.dif, self.nom = 0, 2, profils.actuel()
        p = dict(police=("Century", 14, "bold"), tags=(TAG,))
        cv.create_rectangle(0, 0, LARGEUR_PIXEL_FENETRE, HAUTEUR_PIXEL_FENETRE, fill="#373737", outline="#373737", tags=TAG)
        self.titre = cv.create_text(640, 50, text="Jeu en ligne (2 à 6 joueurs)", fill="#ffffff", font=("Bell MT", 40), tags=TAG)
        for x, texte in ((330, "Créer une partie"), (950, "Rejoindre une partie")):
            cv.create_text(x, 130, text=texte, fill="#ffffff", font=("Bell MT", 22, "bold"), tags=TAG)
        self.p_mode = Pastille(cv, (330, 190), 320, 46, " ", self.changer_mode, style="gris", info="Changer de mode", **p)
        self.p_dif = Pastille(cv, (330, 248), 320, 46, " ", self.changer_dif, style="gris", info="Changer la difficulté", **p)
        self.maj_choix()
        Pastille(cv, (330, 316), 260, 50, "Créer la salle", self.creer, style="bleu", **p)
        cv.create_text(950, 190, text="Code de la partie (6 chiffres) :", fill="#ffffff", font=("Century", 13), tags=TAG)
        self.entree = tk.Entry(cv, width=20, font=("Century", 14), justify="center", relief="flat",
                               highlightthickness=3, highlightbackground="#939393", highlightcolor="#5C8DBD")
        self.entree.bind("<Return>", lambda e: self.rejoindre())
        cv.create_window(950, 240, window=self.entree, tags=TAG)
        Pastille(cv, (950, 316), 260, 50, "Rejoindre", self.rejoindre, style="bleu", **p)
        portee = ("Les joueurs peuvent être n'importe où : tout passe par le relais, sans toucher au pare-feu. " if RELAIS
                  else "Tous les joueurs doivent être sur le même réseau (même Wi-Fi). ")
        cv.create_text(640, 415, width=1050, fill="#BBBBBB", font=("Century", 11), justify=tk.CENTER, tags=TAG,
                       text=(f"{portee}L'hôte crée la salle, "
                             f"les autres tapent son code à 6 chiffres (valable {DUREE_CODE // 60} min). Jusqu'à 5 amis peuvent le rejoindre, "
                             "puis l'hôte lance la partie. Le classement se remplit au fur et à mesure des arrivées."))
        self.liste = cv.create_text(640, 495, width=1050, fill="#ffffff", font=("Century", 14, "bold"),
                                    justify=tk.CENTER, tags=TAG)
        self.statut = cv.create_text(640, 565, width=1050, fill="#F1C40F", font=("Century", 13, "bold"),
                                     justify=tk.CENTER, tags=TAG)
        self.p_lancer = Pastille(cv, (900, 650), 280, 50, "Lancer la partie", self.demarrer_hote, style="bleu",
                                 police=p["police"], tags=(TAG, "lancer"))
        cv.itemconfig("lancer", state="hidden")
        Pastille(cv, (500, 650), 240, 50, "Retour", self.retour, style="gris", **p)
        self.attendre()

    def maj_choix(self):
        for pastille, texte in ((self.p_mode, f"Mode : {MODES[self.mode_i].capitalize()}"),
                                (self.p_dif, f"Difficulté : {DIFS[self.dif]}")):
            self.cv.itemconfig(pastille.parts["texte"], text=texte)

    def changer_mode(self):
        self.mode_i = (self.mode_i + 1) % len(MODES)
        self.maj_choix()

    def changer_dif(self):
        self.dif = self.dif % 4 + 1
        self.maj_choix()

    def dire(self, texte):
        self.cv.delete("copier")  # le bouton ne reste qu'à côté de l'adresse
        self.cv.itemconfig(self.statut, text=texte)

    def afficher_salle(self, joueurs):
        noms = [joueurs[k] for k in sorted(joueurs)]
        self.cv.itemconfig(self.liste, text=f"Dans la salle ({len(noms)}/6) : " + " · ".join(noms))

    def creer(self):
        if self.liaison:
            return
        self.role, self.liaison = "hote", Liaison("hote")
        self.liaison.heberger()
        if self.liaison.etat != "erreur":
            self.afficher_code()
            self.afficher_salle({0: self.nom})

    def afficher_code(self):
        fin = time.strftime("%H:%M", time.localtime(self.liaison.expiration))
        self.dire(f"Code de la partie : {self.liaison.code}   (valable jusqu'à {fin})")
        self.bouton_copier(self.liaison.code)

    def bouton_copier(self, code):
        """Petit bouton à droite du code de la partie."""
        def copier():
            ok = copier_texte(self.cv, code)
            self.cv.itemconfig(bouton.parts["texte"], text="Copié ✓" if ok else "Échec")
        droite = self.cv.bbox(self.statut)[2]
        bouton = Pastille(self.cv, (droite + 66, 565), 104, 32, "Copier", copier, style="gris",
                          police=("Century", 11, "bold"), info="Copier le code de la partie",
                          tags=(TAG, "copier"), epaisseur=2)

    def rejoindre(self):
        if self.liaison or not self.entree.get().strip():
            return
        self.role, self.liaison = "invite", Liaison("invite")
        self.liaison.rejoindre(self.entree.get())
        self.dire("Connexion en cours…")

    def attendre(self):
        if not self.cv.find_withtag(self.titre):  # page quittée
            return
        liaison = self.liaison
        if liaison and liaison.etat == "erreur":
            self.dire(liaison.erreur)
            liaison.fermer()
            self.liaison = liaison = None
        if liaison and self.role == "hote":
            if time.time() >= liaison.expiration:  # code périmé : on en affiche un nouveau
                liaison.nouveau_code()
                self.afficher_code()
            joueurs = {0: self.nom, **dict(liaison.noms)}
            if joueurs != self.salle:  # quelqu'un est arrivé ou parti : tout le monde voit la salle
                self.salle = joueurs
                self.afficher_salle(joueurs)
                liaison.envoyer({"type": "salle", "joueurs": joueurs})
            self.cv.itemconfig("lancer", state="normal" if len(joueurs) > 1 else "hidden")
        elif liaison and self.role == "invite":
            if liaison.etat == "connecte" and not self.salle:
                self.salle = {-1: self.nom}
                liaison.envoyer({"type": "nom", "nom": self.nom})
                self.dire("Connecté ! En attendant que l'hôte lance la partie…")
            elif liaison.etat == "ferme":
                self.dire("L'hôte a fermé la salle.")
                self.liaison = liaison = None
            for m in liaison.recevoir() if liaison else []:
                if m.get("type") == "salle":
                    self.afficher_salle({int(k): v for k, v in m["joueurs"].items()})
                elif m.get("type") == "start":
                    joueurs = {int(k): v for k, v in m["joueurs"].items()}
                    moi = liaison.mon_id
                    self.lancer(m["mode"], m["dif"], m["graine"], (m["depart"], m["sol"], m["info"]),
                                {k: v for k, v in joueurs.items() if k != moi}, moi)
                    return
        self.cv.after(200, self.attendre)

    def demarrer_hote(self):
        liaison = self.liaison
        if not liaison or not liaison.clients:
            return self.dire("Attends qu'au moins un ami rejoigne la salle.")
        liaison.arreter_accepter()
        joueurs = {0: self.nom, **dict(liaison.noms)}
        mode, graine = MODES[self.mode_i], random.randrange(10 ** 5)
        if mode == "hitori":  # la taille de la grille dépend de la difficulté
            depart, noires = generer_hitori({1: 5, 2: 6, 3: 7, 4: 8}[self.dif])
            sol, info = sorted(noires), {}
        else:
            depart, sol, info = generer(mode, self.dif, graine)
        liaison.envoyer({"type": "start", "mode": mode, "dif": self.dif, "graine": graine, "depart": depart,
                         "sol": sol, "info": info, "joueurs": joueurs})
        self.lancer(mode, self.dif, graine, (depart, sol, info), {k: v for k, v in joueurs.items() if k != 0}, 0)

    def lancer(self, mode, dif, graine, partie, adversaires, mon_id):
        self.entree.destroy()
        self.cv.delete(TAG, "pastille", "infobulle")
        self.cv.config(cursor="")
        if mode == "hitori":
            Hitori(self.cv, len(partie[0]), dif, duo=self.liaison, adversaires=adversaires, mon_id=mon_id, partie=partie)
        else:
            Jeu(self.cv, mode, dif, graine=graine, duo=self.liaison, adversaires=adversaires, mon_id=mon_id, partie=partie)

    def retour(self):
        if self.liaison:
            self.liaison.fermer()
        self.entree.destroy()
        retour_menu(canvas=self.cv, tags_ou_ids=[TAG])
