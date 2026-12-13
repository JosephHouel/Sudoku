"""Boutons arrondis réutilisables : contour, survol, curseur main, infobulle et état actif / désactivé."""
import itertools
import tkinter as tk

from GUI.widgets import creer_boutton_arrondi

STYLES = {
    "beige": dict(fond="#E0D4C1", bordure="#C9BBA3", survol="#CFC0A8", survol_b="#B3A388", texte="#ffffff"),
    "bleu": dict(fond="#5C8DBD", bordure="#8DB4DA", survol="#4373A3", survol_b="#6FA0D0", texte="#ffffff"),
    "ardoise": dict(fond="#5F6F86", bordure="#93A3B9", survol="#475669", survol_b="#7A8BA3", texte="#ffffff"),
    "gris": dict(fond="#939393", bordure="#ADADAD", survol="#636363", survol_b="#7A7A7A", texte="#ffffff"),
}
_compteur = itertools.count()


class Pastille:
    def __init__(self, canvas, centre, largeur, hauteur, texte, action, style="beige",
                 police=("Century", 15, "bold"), info=None, tags=(), dessin=None, epaisseur=3):
        self.cv, self.action, self.info, self.centre, self.h = canvas, action, info, centre, hauteur
        self.style, self.actif, self.desactive = STYLES[style], False, False
        self.tag = f"pastille{next(_compteur)}"
        s = self.style
        self.parts = creer_boutton_arrondi(
            canvas=canvas, coord=(centre[0] - largeur // 2, centre[1] - hauteur // 2), tag=self.tag,
            largeur=largeur, hauteur=hauteur, texte=texte, couleur_texte=s["texte"], couleur_fond=s["fond"],
            epaisseur_bordure=epaisseur, couleur_bordure=s["bordure"], police=police)
        if dessin:
            dessin(centre[0], centre[1], self.tag)
        canvas.addtag_withtag("pastille", self.tag)
        for t in tags:
            canvas.addtag_withtag(t, self.tag)
        for sequence, fonction in (("<Enter>", self.entrer), ("<Leave>", self.sortir), ("<Button-1>", self.cliquer)):
            canvas.tag_bind(self.tag, sequence, fonction)

    def peindre(self, survol=False):
        s = self.style
        if self.desactive:
            fond, bord = "#CFC9BE", "#DDD8CE"
        elif self.actif:
            fond, bord = ("#2F7D4F", "#7CC49A") if survol else ("#3E9A62", "#9AD8B3")
        else:
            fond, bord = (s["survol"], s["survol_b"]) if survol else (s["fond"], s["bordure"])
        for i in self.parts["fond"]:
            self.cv.itemconfig(i, fill=fond, outline=fond)
        for i in self.parts["bordure"]:
            self.cv.itemconfig(i, fill=bord, outline=bord)

    def entrer(self, _=None):
        if self.desactive:
            return
        self.cv.config(cursor="hand2")
        self.peindre(True)
        if self.info:
            self.infobulle()

    def sortir(self, _=None):
        self.cv.config(cursor="")
        self.cv.delete("infobulle")
        self.peindre()

    def cliquer(self, _=None):
        if self.desactive:
            return
        self.cv.config(cursor="")
        self.cv.delete("infobulle")
        self.action()
        self.peindre(True)

    def infobulle(self):
        t = self.cv.create_text(0, 0, text=self.info, font=("Century", 10), fill="#ffffff", tags="infobulle")
        x1, _, x2, _ = self.cv.bbox(t)
        w = x2 - x1
        cx = min(max(self.centre[0], w // 2 + 14), 1266 - w // 2)
        cy = self.centre[1] + self.h // 2 + 16
        self.cv.coords(t, cx, cy)
        self.cv.create_rectangle(cx - w // 2 - 8, cy - 11, cx + w // 2 + 8, cy + 11, fill="#333333",
                                 outline="#8a8a8a", tags="infobulle")
        self.cv.tag_raise(t)
