"""Courbes de l'Elo et de la progression, affichées par-dessus la page des records."""
import tkinter as tk

from GUI.boutons import Pastille
from Grille.elo import NIVEAUX, rang, historique_elo, historique_progres, txt

TAG, FOND, POLICE = "graphe", "#373737", "Bell MT"
GAUCHE, DROITE, HAUT, BAS = 120, 1180, 120, 580


def _page(canvas, titre):
    """Fond, titre, axes et bouton Retour."""
    canvas.config(cursor="")
    canvas.create_rectangle(0, 0, 1280, 720, fill=FOND, outline=FOND, tags=TAG)
    canvas.create_text(640, 55, text=titre, fill="#ffffff", font=(POLICE, 36), tags=TAG)
    canvas.create_line(GAUCHE, HAUT, GAUCHE, BAS, DROITE, BAS, fill="#999999", tags=TAG)
    Pastille(canvas, (640, 660), 280, 56, "Retour", lambda: canvas.delete(TAG), style="gris",
             police=("Cooper Black", 16), tags=(TAG,))


def _points(valeurs, bas, haut):
    """Étale les valeurs sur toute la largeur, quel que soit leur nombre."""
    y = lambda v: BAS - (v - bas) / (haut - bas) * (BAS - HAUT)
    if len(valeurs) == 1:
        return [((GAUCHE + DROITE) / 2, y(valeurs[0]))], y
    pas = (DROITE - GAUCHE) / (len(valeurs) - 1)
    return [(GAUCHE + i * pas, y(v)) for i, v in enumerate(valeurs)], y


def _texte(canvas, x, y, texte, couleur="#dddddd", ancre=tk.CENTER):
    canvas.create_text(x, y, text=texte, fill=couleur, anchor=ancre, font=(POLICE, 13), tags=TAG)


def _rond(canvas, x, y, couleur):
    canvas.create_oval(x - 3, y - 3, x + 3, y + 3, fill=couleur, outline=couleur, tags=TAG)


def graphe_elo(canvas):
    valeurs = historique_elo()[-200:]
    _page(canvas, "Évolution de l'Elo")
    if not valeurs:
        return _texte(canvas, 640, 350, "Aucune partie classée pour l'instant")
    bas, haut = min(valeurs) - 20, max(valeurs) + 20
    points, y = _points(valeurs, bas, haut)
    for k in range(5):
        v = round(bas + (haut - bas) * k / 4)
        canvas.create_line(GAUCHE, y(v), DROITE, y(v), fill="#555555", dash=(2, 4), tags=TAG)
        _texte(canvas, GAUCHE - 12, y(v), str(v), ancre=tk.E)
    for a, b in zip(points, points[1:]):
        canvas.create_line(*a, *b, width=2, fill="#4AA3FF", tags=TAG)
    if len(points) <= 60:
        for p in points:
            _rond(canvas, *p, "#4AA3FF")
    _texte(canvas, 640, 605, f"{len(valeurs)} dernière(s) partie(s) · actuel : {txt(valeurs[-1])}")


def graphe_progres(canvas):
    valeurs = historique_progres()
    _page(canvas, "Ma progression")
    if not valeurs:
        return _texte(canvas, 640, 350, "Aucune partie enregistrée pour l'instant")
    haut = min(100, max(5, max(valeurs) * 1.15))  # zoom : la progression est lente
    points, y = _points(valeurs, 0, haut)
    for seuil, titre, couleur in NIVEAUX:
        if seuil <= haut:
            canvas.create_line(GAUCHE, y(seuil), DROITE, y(seuil), fill=couleur, dash=(2, 4), tags=TAG)
            _texte(canvas, GAUCHE - 12, y(seuil), f"{seuil} %", couleur, tk.E)
            _texte(canvas, DROITE + 8, y(seuil), titre, couleur, tk.W)
    _texte(canvas, GAUCHE - 12, HAUT - 14, f"{haut:.0f} %", ancre=tk.E)
    for k in range(len(valeurs) - 1):
        (x1, y1), (x2, y2), a, b = points[k], points[k + 1], valeurs[k], valeurs[k + 1]
        # on coupe le segment à chaque changement de niveau pour garder la bonne couleur
        coupes = sorted({0, 1, *((s - a) / (b - a) for s, _, _ in NIVEAUX if min(a, b) < s < max(a, b))})
        for t, u in zip(coupes, coupes[1:]):
            canvas.create_line(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, x1 + (x2 - x1) * u, y1 + (y2 - y1) * u,
                               width=3, fill=rang(a + (b - a) * (t + u) / 2)[1], tags=TAG)
    if len(points) <= 60:
        for p, v in zip(points, valeurs):
            _rond(canvas, *p, rang(v)[1])
    titre, couleur = rang(valeurs[-1])
    _texte(canvas, 640, 605, f"Depuis le début · {titre} : {valeurs[-1]:.1f} %".replace(".", ","), couleur)
