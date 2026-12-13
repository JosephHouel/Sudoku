import tkinter as tk
import json
from Grille.historique import charger
from GUI.animations import supprimer_elements

from GUI.fenetre import LARGEUR_PIXEL_FENETRE, HAUTEUR_PIXEL_FENETRE
from GUI.animations import mouvement_exterieur_fond_menu, retour_menu
from GUI.widgets import creer_boutton_arrondi, survole_non_survole, creer_fiche_puzzle
from GUI.interface_jeu_puzzle import aller_grille_puzzle

def aller_puzzle(canvas: tk.Canvas) -> None:

    mouvement_exterieur_fond_menu(canvas=canvas)

    TAG: str = "puzzle"

    COULEUR_FOND: str = "#373737"

    canvas.create_rectangle(
        ((0, 0), (LARGEUR_PIXEL_FENETRE, HAUTEUR_PIXEL_FENETRE)), 
        fill=COULEUR_FOND, 
        outline=COULEUR_FOND, 
        tags=TAG
    )
    
    COULEUR_TEXT: str = "#ffffff"
    POLICE: str = "Bell MT"

    canvas.create_text(
        (LARGEUR_PIXEL_FENETRE - 165, 200), 
        anchor=tk.E, text="Puzzles", 
        fill=COULEUR_TEXT, 
        font=(POLICE, 60), 
        tags=TAG
    )
    
    COULEUR_CANVAS_DEFILEMENT: str = "#4E4E4E"
    X_CANVAS_DEFILEMENT: int = 0
    Y_CANVAS_DEFILEMENT: int = 0
    LARGEUR_CANVAS_DEFILEMENT: int = 700
    HAUTEUR_CANVAS_DEFILEMENT: int = HAUTEUR_PIXEL_FENETRE

    canvas_defilement: tk.Canvas = tk.Canvas(
        master=canvas, 
        bg=COULEUR_CANVAS_DEFILEMENT, 
        width=LARGEUR_CANVAS_DEFILEMENT,
        height=HAUTEUR_CANVAS_DEFILEMENT
    )
    
    canvas_defilement.place(
        x=X_CANVAS_DEFILEMENT,
        y=Y_CANVAS_DEFILEMENT,
        anchor=tk.NW
    )
    
    barre_defilement: tk.Scrollbar = tk.Scrollbar(
        master=canvas, 
        bg=COULEUR_CANVAS_DEFILEMENT,
        command=canvas_defilement.yview
    )
    
    canvas_defilement.config(yscrollcommand=barre_defilement.set)

    LARGEUR_BARRE_DEFILEMENT: int = 17
    X_BARRE_DEFILEMENT: int = X_CANVAS_DEFILEMENT + LARGEUR_CANVAS_DEFILEMENT - LARGEUR_BARRE_DEFILEMENT
    Y_BARRE_DEFILEMENT: int = Y_CANVAS_DEFILEMENT

    canvas.create_window(
        (X_BARRE_DEFILEMENT, Y_BARRE_DEFILEMENT), 
        anchor=tk.NW, 
        window=barre_defilement, 
        width=LARGEUR_BARRE_DEFILEMENT, 
        height=HAUTEUR_CANVAS_DEFILEMENT, 
        tags=TAG
    )
    
    LARGEUR_BOUTON: int = 300
    HAUTEUR_BOUTON: int = 124
    X_BOUTON: int = LARGEUR_PIXEL_FENETRE - LARGEUR_BOUTON - 130
    Y_BOUTON: int = HAUTEUR_PIXEL_FENETRE - HAUTEUR_BOUTON - 80

    COULEURS_BOUTON_RETOUR: dict[str, str] = {
        "couleur_fond" : "#939393",
        "couleur_bordure" : "#ADADAD", 
        "couleur_fond_surv" : "#636363",
        "couleur_bordure_surv" : "#454545"
    }

    TAG_RETOUR: str = "bouton_menu_sauv_retour"

    bouton_retour: dict[str, list[int] | int] = \
        creer_boutton_arrondi(
            canvas=canvas, 
            coord=(X_BOUTON, Y_BOUTON), 
            tag=TAG_RETOUR, 
            texte="Retour", 
            largeur=LARGEUR_BOUTON, 
            hauteur=HAUTEUR_BOUTON, 
            police=("Cooper Black", 16), 
            epaisseur_bordure=2, 
            couleur_texte="#ffffff", 
            couleur_fond=COULEURS_BOUTON_RETOUR["couleur_fond"], 
            couleur_bordure=COULEURS_BOUTON_RETOUR["couleur_bordure"]
        )
    
    survole_non_survole(
        canvas=canvas, 
        tags_ou_ids=[TAG_RETOUR], 
        fond=bouton_retour["fond"], 
        bordure=bouton_retour["bordure"], 
        couleurs=COULEURS_BOUTON_RETOUR
    )
    
    canvas.tag_bind(
        tagOrId=TAG_RETOUR, 
        sequence="<Button-1>", 
        func=lambda event: retour_menu(
            canvas=canvas,
            tags_ou_ids=[TAG, TAG_RETOUR], 
            widgets=[canvas_defilement]
        )
    )

    # une seule liste déroulante : puzzles d'origine puis grilles harmonieuses, présentés pareil
    with open("Puzzles/Groupe_de_puzzles.json", encoding="utf-8") as f:
        origine = json.load(f)
    with open("Puzzles/motifs.json", encoding="utf-8") as f:
        motifs = json.load(f)
    parties = charger()["parties"]
    normal = {"couleur_fond": "#555555", "couleur_bordure": "#666666",
              "couleur_fond_surv": "#474747", "couleur_bordure_surv": "#393939"}
    vert = {"couleur_fond": "#2E8B57", "couleur_bordure": "#57C485",
            "couleur_fond_surv": "#256F46", "couleur_bordure_surv": "#3FA56C"}

    def ouvrir(groupe, nom):
        aller_grille_puzzle(canvas=canvas, type_grille=groupe, difficulte=None, nom_puzzle=nom,
                            tags_ou_ids_page_suppr=[TAG, TAG_RETOUR], widgets_page_suppr=[canvas_defilement],
                            grille_par_defaut=origine[groupe][nom],
                            grille_progression=origine[groupe].get(nom + "_progression"))

    def ouvrir_motif(cle):
        from GUI.jeu import Jeu
        d = motifs[cle]
        supprimer_elements(canvas=canvas, tags_ou_ids=[TAG, TAG_RETOUR], widgets=[canvas_defilement])
        Jeu(canvas, cle.split("|")[0], 2, partie=(d["depart"], d["sol"], dict(d["info"], motif=cle, puzzle=cle)),
            progres=origine.get("Motifs", {}).get(cle + "_progression"))

    sections = {m: [] for m in ("sudoku", "windoku", "diagonal", "consécutif", "chaos", "16x16")}
    for mode, groupe in (("sudoku", "Classique"), ("windoku", "Windoku")):
        for nom, grille in origine[groupe].items():
            if not nom.endswith(("_progression", "_resolu", "_temps", "_erreurs")):
                temps = origine[groupe].get(nom + "_temps") if origine[groupe].get(nom + "_resolu") else None
                sections[mode].append((grille, temps, origine[groupe].get(nom + "_resolu"),
                                       lambda g=groupe, n=nom: ouvrir(g, n)))
    for cle, d in motifs.items():
        finis = [p["temps"] for p in parties if p.get("motif") == cle]
        sections[cle.split("|")[0]].append((d["depart"], min(finis, default=None), bool(finis),
                                            lambda c=cle: ouvrir_motif(c)))

    y = 30
    for mode, fiches in sections.items():
        canvas_defilement.create_text(20, y, anchor=tk.NW, text=f"{mode.capitalize()}:", fill=COULEUR_TEXT,
                                      font=(POLICE, 28), tags=TAG)
        y += 70
        for i, (grille, temps, resolu, action) in enumerate(fiches):
            x, haut = (20, 350)[i % 2], y + 140 * (i // 2)
            fiche = creer_fiche_puzzle(canvas=canvas_defilement, coord=(x, haut), largeur=306, hauteur=120,
                                       tag=TAG, image=grille, couleur_fond=normal["couleur_fond"],
                                       couleur_bordure=normal["couleur_bordure"], couleur_texte="#ffffff",
                                       epaisseur_bordure_fiche=7, epaisseur_bordure_boutons=5,
                                       style_police_boutons="Cooper Black")
            bouton = fiche["bouton_charger"]
            items = [bouton["fond"], *bouton["bordure"], bouton["texte"]]
            couleurs = vert if resolu else normal
            if resolu:
                for partie in (fiche["fiche"], bouton):
                    canvas_defilement.itemconfig(partie["fond"], fill=vert["couleur_fond"], outline=vert["couleur_fond"])
                    for item in partie["bordure"]:
                        canvas_defilement.itemconfig(item, fill=vert["couleur_bordure"])
                canvas_defilement.itemconfig(bouton["texte"], text="Résolu ✓")
            if temps is not None:
                canvas_defilement.create_text(x + 214, haut + 103, text=f"record {temps // 60:02d}:{temps % 60:02d}",
                                              fill="#ffffff", font=("Century", 10), tags=TAG)
            survole_non_survole(canvas=canvas_defilement, tags_ou_ids=items, fond=[bouton["fond"]],
                                bordure=bouton["bordure"], couleurs=couleurs)
            for item in items:
                canvas_defilement.tag_bind(item, "<Button-1>", lambda e, a=action: a())
        y += 140 * ((len(fiches) + 1) // 2) + 20

    canvas_defilement.config(scrollregion=(0, 0, 700, y), yscrollincrement=30)
    canvas_defilement.bind("<MouseWheel>", lambda e: canvas_defilement.yview_scroll(-2 if e.delta > 0 else 2, "units"))
    canvas_defilement.bind("<Button-4>", lambda e: canvas_defilement.yview_scroll(-2, "units"))
    canvas_defilement.bind("<Button-5>", lambda e: canvas_defilement.yview_scroll(2, "units"))
