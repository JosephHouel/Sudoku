"""Grilles harmonieuses préchargées, avec le record de chacune."""
import json
import tkinter as tk

from GUI.animations import retour_menu
from GUI.boutons import Pastille
from Grille.historique import charger


def aller_motifs(canvas):
    tag, fond = "motifs", "#373737"
    with open("Puzzles/motifs.json", encoding="utf-8") as f:
        grilles = json.load(f)
    parties = charger()["parties"]
    canvas.create_rectangle(0, 0, 1280, 720, fill=fond, outline=fond, tags=tag)
    finis = {p.get("motif") for p in parties} & set(grilles)
    canvas.create_text(640, 45, text=f"Grilles harmonieuses · {len(finis)}/{len(grilles)}", fill="#ffffff",
                       font=("Bell MT", 34), tags=tag)
    vue = tk.Canvas(canvas, width=1140, height=530, bg=fond, highlightthickness=0, yscrollincrement=30)
    barre = tk.Scrollbar(canvas, command=vue.yview)
    vue.config(yscrollcommand=barre.set)
    canvas.create_window(630, 355, window=vue, tags=tag)
    canvas.create_window(1215, 355, window=barre, height=530, tags=tag)

    def fermer():
        vue.destroy()
        barre.destroy()
        canvas.delete(tag, "infobulle")

    def jouer(cle):
        from GUI.jeu import Jeu
        from GUI.hitori import Hitori
        d, mode = grilles[cle], cle.split("|")[0]
        fermer()
        if mode == "hitori":
            Hitori(canvas, len(d["depart"]), 2, partie=(d["depart"], d["sol"]), motif=cle)
        else:
            Jeu(canvas, mode, 2, partie=(d["depart"], d["sol"], dict(d["info"], motif=cle)))

    modes = list(dict.fromkeys(c.split("|")[0] for c in grilles))
    for ligne, mode in enumerate(modes):
        y = ligne * 235
        vue.create_text(10, y + 18, text=mode.capitalize(), anchor=tk.W, fill="#ffffff", font=("Bell MT", 20, "bold"))
        for k, cle in enumerate(c for c in grilles if c.startswith(mode + "|")):
            g, x, t = grilles[cle]["depart"], 10 + 285 * k, "g%d_%d" % (ligne, k)
            temps = [p["temps"] for p in parties if p.get("motif") == cle]
            vue.create_rectangle(x, y + 40, x + 270, y + 225, fill="#4a4a4a",
                                 outline="#2ECC71" if temps else "#666666", width=3, tags=t)
            n = len(g)
            c = 144 / n
            for i in range(n * n):  # aperçu du dessin formé par les chiffres
                px, py = x + 63 + i % n * c, y + 48 + i // n * c
                plein = mode != "hitori" and g[i // n][i % n]  # ne pas dévoiler la solution du Hitori
                vue.create_rectangle(px, py, px + c, py + c, outline="#999999", tags=t,
                                     fill="#5C8DBD" if plein else "#eeeeee")
            best = f"record {min(temps) // 60:02d}:{min(temps) % 60:02d}" if temps else "à découvrir"
            vue.create_text(x + 135, y + 209, text=f"{cle.split('|')[1]} · {best}", fill="#ffffff",
                            font=("Century", 12), tags=t)
            vue.tag_bind(t, "<Button-1>", lambda e, cle=cle: jouer(cle))
    vue.config(scrollregion=(0, 0, 1140, 235 * len(modes)))
    vue.bind("<MouseWheel>", lambda e: vue.yview_scroll(-2 if e.delta > 0 else 2, "units"))
    vue.bind("<Button-4>", lambda e: vue.yview_scroll(-2, "units"))
    vue.bind("<Button-5>", lambda e: vue.yview_scroll(2, "units"))

    def retour():
        fermer()
        retour_menu(canvas=canvas, tags_ou_ids=[])
    Pastille(canvas, (640, 672), 260, 52, "Retour", retour, style="gris", police=("Cooper Black", 16), tags=(tag,))
