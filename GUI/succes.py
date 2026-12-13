"""Page déroulante de tous les succès, rangés par catégories."""
import tkinter as tk

from GUI.boutons import Pastille
from Grille.historique import charger, comptees, SUCCES, CATEGORIES, NOMS_RANGS

TEINTES = ("#CD7F32", "#C7CDD4", "#F1C40F", "#C77DFF")  # bronze, argent, or, légende
FOND = "#373737"


def aller_succes(canvas: tk.Canvas, retour) -> None:
    h, tag = charger(), "succes"
    canvas.create_rectangle(0, 0, 1280, 720, fill=FOND, outline=FOND, tags=tag)
    canvas.create_text(640, 45, text="Tous les succès", fill="#ffffff", font=("Bell MT", 40), tags=tag)
    vue = tk.Canvas(canvas, width=1100, height=520, bg=FOND, highlightthickness=0, yscrollincrement=30)
    barre = tk.Scrollbar(canvas, orient="vertical", command=vue.yview)
    vue.config(yscrollcommand=barre.set)
    canvas.create_window(630, 355, window=vue, tags=tag)
    canvas.create_window(1195, 355, window=barre, height=520, tags=tag)

    y = 10
    for cat in CATEGORIES:
        liste = [(k, v) for k, v in SUCCES.items() if v[0] == cat]
        fait = sum(k in h["succes"] for k, _ in liste)
        vue.create_text(10, y + 15, text=f"{cat}  ({fait}/{len(liste)})", fill="#ffffff",
                        font=("Bell MT", 22, "bold"), anchor=tk.W)
        y += 42
        for i, (cle, (_, nom, desc, rang, but, mesure)) in enumerate(liste):
            x, haut = 10 + 545 * (i % 2), y + 98 * (i // 2)
            ok, teinte = cle in h["succes"], TEINTES[rang]
            valeur = but if ok else min(mesure(comptees(h["parties"], cle)), but)
            vue.create_rectangle(x, haut, x + 530, haut + 88, fill="#4a4a4a" if ok else "#3f3f3f",
                                 outline=teinte if ok else "#555555", width=2)
            vue.create_oval(x + 14, haut + 18, x + 66, haut + 70, fill=teinte if ok else FOND,
                            outline=teinte, width=3)
            vue.create_text(x + 40, haut + 44, text="★" if ok else "☆", fill=FOND if ok else teinte,
                            font=("Century", 20))
            vue.create_text(x + 82, haut + 22, text=nom, fill="#ffffff" if ok else "#bbbbbb",
                            font=("Century", 14, "bold"), anchor=tk.W)
            vue.create_text(x + 515, haut + 22, text=NOMS_RANGS[rang], fill=teinte,
                            font=("Century", 11, "italic"), anchor=tk.E)
            vue.create_text(x + 82, haut + 47, text=desc, fill="#dddddd" if ok else "#999999",
                            font=("Century", 11), anchor=tk.W)
            vue.create_rectangle(x + 82, haut + 68, x + 440, haut + 74, fill="#2b2b2b", outline="")
            if valeur:
                vue.create_rectangle(x + 82, haut + 68, x + 82 + 358 * valeur // but, haut + 74,
                                     fill=teinte, outline="")
            vue.create_text(x + 515, haut + 71, text=f"{valeur}/{but}", fill="#bbbbbb",
                            font=("Century", 10), anchor=tk.E)
        y += 98 * ((len(liste) + 1) // 2) + 14
    vue.config(scrollregion=(0, 0, 1100, y))

    # molette (Windows / macOS / Linux) et flèches
    vue.bind("<MouseWheel>", lambda e: vue.yview_scroll(-2 if e.delta > 0 else 2, "units"))
    vue.bind("<Button-4>", lambda e: vue.yview_scroll(-2, "units"))
    vue.bind("<Button-5>", lambda e: vue.yview_scroll(2, "units"))
    vue.bind("<Up>", lambda e: vue.yview_scroll(-2, "units"))
    vue.bind("<Down>", lambda e: vue.yview_scroll(2, "units"))
    vue.focus_set()

    def fermer():
        vue.destroy()
        barre.destroy()
        canvas.delete(tag)
        retour()
    Pastille(canvas, (640, 668), 280, 56, "Retour", fermer, style="gris", police=("Cooper Black", 16), tags=(tag,))
