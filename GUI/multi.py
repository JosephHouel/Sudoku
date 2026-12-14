"""Fonctions communes au jeu en ligne (2 à 6 joueurs) : tableau en direct, chat, classement final animé.
Utilisées par Jeu et par Hitori, qui fournissent : cv, duo, adv, mon_id, mon_temps, mon_n, total, message,
horloge, modal, TAG, pal()."""
import tkinter as tk

from GUI.boutons import Pastille
from Grille.elo import elo, txt as txt_elo
from GUI.decorations import creer_cadre

PODIUM = ["#F5C542", "#C9CED6", "#D9955B"]  # or, argent, bronze ; les autres rangs ont une couleur plus neutre


def rang_txt(k):
    return "1er" if k == 0 else f"{k + 1}e"


def couleur_rang(k):
    return PODIUM[k] if k < 3 else "#E3EAF2"


class Multi:
    def creer_chat(self):
        """Discussion avec l'adversaire, en bas à droite."""
        cv, T = self.cv, self.pal()
        self.duo.envoyer({"type": "elo", "elo": elo()})
        self.chat, self.chat_entree = [], tk.Entry(cv, font=("Century", 11), relief="flat", highlightthickness=2,
                                                   highlightbackground="#939393", highlightcolor="#5C8DBD")
        cv.create_rectangle(975, 560, 1265, 714, fill=T["case"], outline=T["trait"], width=2, tags=(self.TAG, "chat"))
        self.chat_texte = cv.create_text(982, 565, anchor=tk.NW, width=276, font=("Century", 10), fill=T["texte"],
                                         text="Chat : écris à ton adversaire", tags=(self.TAG, "chat"))
        cv.create_window(1085, 697, window=self.chat_entree, width=185, height=26, tags=(self.TAG, "chat"))
        self.chat_entree.bind("<Return>", lambda e: self.envoyer_chat())
        Pastille(cv, (1238, 697), 48, 26, "OK", self.envoyer_chat, style="bleu", police=("Century", 10, "bold"),
                 info="Envoyer (Entrée)", tags=(self.TAG, "chat"), epaisseur=2)

    def message_chat(self, ligne):
        """Ajoute une ligne et n'affiche que les plus récentes qui tiennent dans le cadre."""
        self.chat.append(ligne)
        gardes, lignes = [], 0
        for l in reversed(self.chat):
            lignes += 1 + len(l) // 38
            if lignes > 7:
                break
            gardes.insert(0, l)
        self.cv.itemconfig(self.chat_texte, text="\n".join(gardes))

    def envoyer_chat(self):
        texte = self.chat_entree.get().strip()[:120]
        if not texte:
            return
        if not self.duo or not any(x["present"] for x in self.adv.values()):
            return self.message_chat("(plus personne en face)")
        self.duo.envoyer({"type": "chat", "texte": texte})
        self.message_chat(f"Moi : {texte}")
        self.chat_entree.delete(0, tk.END)

    def dire(self, texte):
        """Petit texte d'aide au-dessus de la grille, qui s'efface tout seul."""
        self.cv.delete("indice")
        self.cv.create_text(640, 40, text=texte, width=900, font=("Century", 12), fill=self.pal()["texte"],
                            tags=(self.TAG, "indice"))
        self.cv.after(9000, lambda: self.cv.delete("indice"))

    def lignes(self):
        """Joueurs classés : (ceux qui ont fini par temps, ceux qui jouent par progression, ceux qui sont partis)."""
        toutes = [{"id": self.mon_id, "nom": "Toi", "temps": self.mon_temps, "n": self.mon_n, "present": True,
                   "moi": True, "elo": elo()}] + [dict(a, id=k, moi=False) for k, a in self.adv.items()]
        finis = sorted((l for l in toutes if l["temps"] is not None), key=lambda l: l["temps"])
        en_jeu = sorted((l for l in toutes if l["temps"] is None and l["present"]), key=lambda l: -l["n"])
        return finis, en_jeu, [l for l in toutes if l["temps"] is None and not l["present"]]

    def maj_tableau(self):
        """Tableau en direct à gauche : les arrivées se placent au podium au fur et à mesure."""
        finis, en_jeu, partis = self.lignes()
        signature = [(l["id"], l["temps"], l["n"], l["present"], l.get("elo")) for l in finis + en_jeu + partis]
        if signature == self.signature:
            return
        self.signature = signature
        cv, T = self.cv, self.pal()
        cv.delete("tab")
        cv.create_text(160, 64, text="Classement", font=("Bell MT", 16, "bold"), fill=T["texte"], tags=(self.TAG, "tab"))
        y = 86
        for k, l in enumerate(finis + en_jeu + partis):
            fini, parti = l["temps"] is not None, l in partis
            fond = couleur_rang(k) if fini else T["verr"] if parti else T["case"]
            texte = "#222222" if fini else "#888888" if parti else T["texte"]
            cv.create_rectangle(20, y, 300, y + 36, fill=fond, outline=T["trait"], tags=(self.TAG, "tab"))
            droite = f"{l['temps'] // 60:02d}:{l['temps'] % 60:02d}" if fini else "parti" if parti else f"{l['n']}/{self.total}"
            for x, txt, ancre, police in ((32, rang_txt(k) if fini else "—" if not parti else "×", tk.W, ("Century", 11, "bold")),
                                          (76, l["nom"][:10], tk.W, ("Century", 11, "bold" if l["moi"] else "normal")),
                                          (290, droite, tk.E, ("Century", 11))):
                cv.create_text(x, y + (13 if x == 76 else 18), text=txt, anchor=ancre, font=police, fill=texte, tags=(self.TAG, "tab"))
            cv.create_text(76, y + 27, text=f"Elo {txt_elo(l['elo']) if isinstance(l.get('elo'), (int, float)) else '…'}", anchor=tk.W, font=("Century", 8),
                           fill=texte, tags=(self.TAG, "tab"))
            y += 39

    def verifier_fin(self):
        """Quand tout le monde a fini (ou quitté), le classement final glisse à l'écran."""
        if self.final_montre or self.mon_temps is None:
            return
        if any(a["temps"] is None and a["present"] for a in self.adv.values()):
            return
        if not any(a["temps"] is not None for a in self.adv.values()):
            return
        self.final_montre = True
        self.cv.after(1200, self.classement_final)

    def classement_final(self):
        cv = self.cv
        if not cv.find_withtag(self.horloge):
            return
        finis, _, partis = self.lignes()
        lignes = finis + partis
        h = 135 + 56 * len(lignes)
        x0, y0 = 340, (720 - h) // 2
        creer_cadre(canvas=cv, coord=(x0, y0), largeur=600, hauteur=h, couleur="#4373A3", rayon_coins=20, tag="final")
        cv.create_text(640, y0 + 40, text="Classement final", fill="#ffffff", font=("Cooper Black", 22), tags="final")
        for k, l in enumerate(lignes):
            y, fini = y0 + 80 + 56 * k, l["temps"] is not None
            fond = couleur_rang(k) if fini else "#9AA7B5"
            items = [cv.create_rectangle(x0 + 30, y, x0 + 570, y + 46, fill=fond, outline="#ffffff", width=2, tags="final"),
                     cv.create_text(x0 + 60, y + 23, text=rang_txt(k) if fini else "×", anchor=tk.W,
                                    font=("Century", 18, "bold"), fill="#222222", tags="final"),
                     cv.create_text(x0 + 130, y + 17, text=l["nom"] + (" (toi)" if l["moi"] else ""), anchor=tk.W,
                                    font=("Century", 16, "bold" if l["moi"] else "normal"), fill="#222222", tags="final"),
                     cv.create_text(x0 + 550, y + 23, anchor=tk.E, font=("Century", 16), fill="#222222", tags="final",
                                    text=f"{l['temps'] // 60:02d}:{l['temps'] % 60:02d}" if fini else "abandon")]
            items.append(cv.create_text(x0 + 130, y + 37, text=f"Elo {txt_elo(l['elo']) if isinstance(l.get('elo'), (int, float)) else '…'}", anchor=tk.W,
                                        font=("Century", 9), fill="#222222", tags="final"))
            for it in items:
                cv.move(it, 700, 0)  # hors écran, à droite
            self.glisser(items, 250 * k)

        def fermer(ok):
            cv.delete("final")
            cv.delete("infobulle")
            self.modal = None
        self.modal = fermer
        Pastille(cv, (640, y0 + h - 32), 200, 46, "Fermer", lambda: fermer(True), style="bleu",
                 police=("Cooper Black", 16), tags=("final",), epaisseur=2)

    def glisser(self, items, delai, reste=700):
        """Les lignes arrivent de la droite en ralentissant, l'une après l'autre."""
        if delai > 0:
            self.cv.after(delai, self.glisser, items, 0, reste)
            return
        pas = max(1, int(reste * 0.22))
        for it in items:
            self.cv.move(it, -pas, 0)
        if reste - pas > 0:
            self.cv.after(25, self.glisser, items, 0, reste - pas)

    def ecouter(self):
        """Messages des autres joueurs : leur progression, leur chat, leur arrivée ou leur départ."""
        if not self.duo or not self.cv.find_withtag(self.horloge):
            return
        for m in self.duo.recevoir():
            genre, a = m.get("type"), self.adv.get(m.get("de", 0))
            if a is None:
                continue
            if genre == "elo":
                a["elo"] = m.get("elo")
            elif genre == "chat":
                self.message_chat(f"{a['nom']} : {str(m.get('texte', ''))[:120]}")
            elif genre == "prog":
                a["n"] = m["n"]
            elif genre == "fini" and a["temps"] is None:
                a["temps"], a["n"] = m["temps"], self.total
                finis = self.lignes()[0]
                k = [l["id"] for l in finis].index(m["de"])
                self.dire(f"{a['nom']} a terminé {rang_txt(k)} !")
            elif genre in ("abandon", "fin_connexion"):
                if genre == "fin_connexion" and self.duo.role == "invite":  # l'hôte est parti : plus personne
                    for x in self.adv.values():
                        x["present"] = False
                else:
                    a["present"] = False
                if not any(x["present"] or x["temps"] is not None for x in self.adv.values()) and not self.fini:
                    self.cv.itemconfig(self.message, text="Tous tes adversaires sont partis.\nTu peux finir en solo.")
        self.maj_tableau()
        self.verifier_fin()
        self.cv.after(300, self.ecouter)
