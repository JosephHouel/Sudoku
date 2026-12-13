import tkinter as tk
import datetime
import math
from PIL import Image, ImageTk

from GUI.fenetre import LARGEUR_PIXEL_FENETRE, HAUTEUR_PIXEL_FENETRE
from GUI.decorations import creer_cadre

from Grille.sauvegarde import sauvegarder, compter_parties_terminees
from Grille.verification import verification_sudoku_classique_complet
from Grille.affichage_cases_contraintes import afficher_contraintes_classique


COULEUR_CASE: str = "#ffffff"
COULEUR_CASE_VERR: str = "#F0F0F0"
COULEUR_CASE_AIDE: str= "#99FF99"
COULEUR_CASE_AIDE_PROBLEME: str = "#FF6666"
COULEUR_CASE_PROBLEME: str = "#ffb4b4"
COULEUR_CASE_PROBLEME_VERR: str = "#d99b9b"
COULEUR_CASE_CONTRAINTE: str = "#e1fbff"
COULEUR_CASE_CONTRAINTE_VERR: str = "#c8dee1"
COULEUR_CASE_CONTRAINTE_AIDE: str = "#99FFBB"
COULEUR_CASE_CONTRAINTE_AIDE_PROBLEME: str = "#FF669C"
COULEUR_CASE_CONTRAINTE_PROBLEME: str = "#f0a9d8"
COULEUR_CASE_CONTRAINTE_PROBLEME_VERR: str = "#d797c2"
COULEUR_CASE_PARTIE_TERMINEE: str = "#bbebbb"


def creer_boutton_arrondi(
        canvas: tk.Canvas, 
        coord: tuple[int, int], 
        tag: str, 
        largeur: int, 
        hauteur: int, 
        texte: str, 
        couleur_texte: str,
        couleur_fond: str, 
        epaisseur_bordure: int, 
        couleur_bordure: str, 
        police: tuple[str | int, ...]
    ) -> dict[str, list[int] | int]:
    """
    Crée un bouton sur le canvas 
    """
    bordure: list[int] = []

    bordure.append(
        canvas.create_arc(
            (coord, 
             (coord[0] + hauteur, coord[1] + hauteur)), 
            fill=couleur_bordure, 
            outline=couleur_bordure, 
            start=90, 
            extent=180, 
            tags=tag
        )
    )

    bordure.append(
        canvas.create_rectangle(
            ((coord[0] + hauteur // 2, coord[1]), 
             (coord[0] + largeur - hauteur // 2, coord[1] + hauteur)), 
            fill=couleur_bordure, 
            outline=couleur_bordure, 
            tags=tag
        )
    )

    bordure.append(
        canvas.create_arc(
            ((coord[0] + largeur - hauteur, coord[1]), 
             (coord[0] + largeur, coord[1] + hauteur)), 
            fill=couleur_bordure, 
            outline=couleur_bordure, 
            start=90, 
            extent=-180, 
            tags=tag
        )
    )
    
    fond: list[int] = []

    fond.append(
        canvas.create_arc(
            ((coord[0] + epaisseur_bordure, coord[1] + epaisseur_bordure), 
             (coord[0] + hauteur - epaisseur_bordure, coord[1] + hauteur - epaisseur_bordure)), 
            fill=couleur_fond, 
            outline=couleur_fond, 
            start=90, 
            extent=180, 
            tags=tag
        )
    )

    fond.append(
        canvas.create_rectangle(
            ((coord[0] + (hauteur - 2 * epaisseur_bordure) // 2, coord[1] + epaisseur_bordure), 
             (coord[0] + largeur - (hauteur - 2 * epaisseur_bordure) // 2, 
              coord[1] + hauteur - epaisseur_bordure)), 
            fill=couleur_fond, 
            outline=couleur_fond, 
            tags=tag
        )
    )

    fond.append(
        canvas.create_arc(
            ((coord[0] + largeur - hauteur + epaisseur_bordure, coord[1] + epaisseur_bordure), 
             (coord[0] + largeur - epaisseur_bordure, coord[1] + hauteur - epaisseur_bordure)), 
            fill=couleur_fond, 
            outline=couleur_fond, 
            start=90, 
            extent=-180, 
            tags=tag
        )
    )
    
    if texte != "":
        texte_bouton: int = canvas.create_text(
            (coord[0] + largeur // 2, coord[1] + hauteur // 2), 
            text=texte, 
            font=police, 
            anchor=tk.CENTER, 
            fill=couleur_texte, 
            tags=tag
        )
        
    return {"fond" : fond, "bordure" : bordure, "texte" : texte_bouton}


def changer_couleurs_boutons(
        canvas: tk.Canvas, 
        fond: list[int], 
        bordure: list[int], 
        couleur_fond: str, 
        couleur_bordure: str
    ) -> None:
    """
    Change les couleurs des éléments
    """
    for id in fond:
        canvas.itemconfig(
            tagOrId=id, 
            fill=couleur_fond, 
            outline=couleur_fond
        )
    for id in bordure:
        canvas.itemconfig(
            tagOrId=id, 
            fill=couleur_bordure, 
            outline=couleur_bordure
        )


def survole_non_survole(
        canvas: tk.Canvas, 
        tags_ou_ids: list[str | int], 
        fond: list[int], 
        bordure: list[int], 
        couleurs: dict[str, str]
    ) -> None:
    """
    Change les couleurs du widgets lorqu'il est survolé et lorsqu'il n'est plus survolé par la souris
    """
    for tag_or_id in tags_ou_ids:

        canvas.tag_bind(
            tagOrId=tag_or_id, 
            sequence="<Enter>", 
            func=lambda event: changer_couleurs_boutons(
                canvas=canvas, 
                fond=fond, 
                bordure=bordure, 
                couleur_fond=couleurs["couleur_fond_surv"], 
                couleur_bordure=couleurs["couleur_bordure_surv"]
            )
        )

        canvas.tag_bind(
            tagOrId=tag_or_id, 
            sequence="<Leave>", 
            func=lambda event: changer_couleurs_boutons(
                canvas=canvas, 
                fond=fond, 
                bordure=bordure, 
                couleur_fond=couleurs["couleur_fond"], 
                couleur_bordure=couleurs["couleur_bordure"]
            )
        )


def bouton_active(
        canvas: tk.Canvas, 
        bouton_act: dict[list[int] | int], 
        boutons_desact: list[dict[list[int] | int]], 
        couleurs_act: dict[str, str],  
        couleurs_desact: dict[str, str], 
        couleurs_bouton_act: dict[str, str], 
        list_couleurs_boutons_desact: list[dict[str, str]]
    ) -> None:
    
    if couleurs_bouton_act.items() == couleurs_act.items():
        couleurs_bouton_act["couleur_fond"] = couleurs_desact["couleur_fond"]
        couleurs_bouton_act["couleur_bordure"] = couleurs_desact["couleur_bordure"]
        couleurs_bouton_act["couleur_fond_surv"] = couleurs_desact["couleur_fond_surv"]
        couleurs_bouton_act["couleur_bordure_surv"] = couleurs_desact["couleur_bordure_surv"]
        fond: int = bouton_act["fond"]
        bordure: list[int] = bouton_act["bordure"]
        changer_couleurs_boutons(
            canvas=canvas, 
            fond=[fond], 
            bordure=bordure, 
            couleur_fond=couleurs_desact["couleur_fond_surv"], 
            couleur_bordure=couleurs_desact["couleur_bordure_surv"]
        )
    else:
        for couleurs in list_couleurs_boutons_desact:
            couleurs["couleur_fond"] = couleurs_desact["couleur_fond"]
            couleurs["couleur_bordure"] = couleurs_desact["couleur_bordure"]
            couleurs["couleur_fond_surv"] = couleurs_desact["couleur_fond_surv"]
            couleurs["couleur_bordure_surv"] = couleurs_desact["couleur_bordure_surv"]

        couleurs_bouton_act["couleur_fond"] = couleurs_act["couleur_fond"]
        couleurs_bouton_act["couleur_bordure"] = couleurs_act["couleur_bordure"]
        couleurs_bouton_act["couleur_fond_surv"] = couleurs_act["couleur_fond_surv"]
        couleurs_bouton_act["couleur_bordure_surv"] = couleurs_act["couleur_bordure_surv"]

        for bouton in boutons_desact:
            fond: int = bouton["fond"]
            bordure: list[int] = bouton["bordure"]
            changer_couleurs_boutons(
                canvas=canvas, 
                fond=[fond], 
                bordure=bordure, 
                couleur_fond=couleurs_desact["couleur_fond"], 
                couleur_bordure=couleurs_desact["couleur_bordure"]
            )

        fond: int = bouton_act["fond"]
        bordure: list[int] = bouton_act["bordure"]
        changer_couleurs_boutons(
            canvas=canvas, 
            fond=[fond], 
            bordure=bordure, 
            couleur_fond=couleurs_act["couleur_fond_surv"], 
            couleur_bordure=couleurs_act["couleur_bordure_surv"]
        )


def desactiver_widget(
        canvas: tk.Canvas, 
        tags_ou_ids: list[str | int]
    ) -> None:
    """
    Desactive les interactions avec les widgets indiqués
    """
    for tag_or_id in tags_ou_ids:
        canvas.itemconfig(
            tagOrId=tag_or_id, 
            state=tk.DISABLED
        )


def activer_widget(
        canvas: tk.Canvas, 
        tags_ou_ids: list[str | int]
    ) -> None:
    """
    Active les interactions avec les widgets indiqués
    """
    for tag_or_id in tags_ou_ids:
        canvas.itemconfig(
            tagOrId=tag_or_id, 
            state=tk.NORMAL
        )


def renvoyer_grille(
        canvas: tk.Canvas, 
        cases: list[dict[str, int]]
    ) -> list[list[int]]:

    grille: list[list[int]] = []
    nombre_cases_cote_grille: int = int(math.sqrt(len(cases)))
    for i in range(nombre_cases_cote_grille):
        rangee: list[int] = []
        for j in range(nombre_cases_cote_grille):
            texte: int = cases[i * nombre_cases_cote_grille + j]["texte"]
            nombre: str = canvas.itemcget(
                tagOrId=texte, 
                option="text"
            )
            if nombre == "":
                nombre = 0
            else:
                nombre = int(nombre)
            rangee.append(nombre)
        grille.append(rangee)
    return grille


def trouver_cases_verrouillee(
        canvas: tk.Canvas,
        cases: list[dict[str, int]]
) -> list[dict[str, int]]:

    cases_verr: list[dict[str, int]] = []
    for case in cases:
        case_vide: int = case["case_vide"]
        if canvas.itemcget(
            tagOrId=case_vide, 
            option="fill"
        ) in [COULEUR_CASE_CONTRAINTE_PROBLEME_VERR, COULEUR_CASE_CONTRAINTE_VERR, 
              COULEUR_CASE_VERR, COULEUR_CASE_PROBLEME_VERR]:
            cases_verr.append(case)
    return cases_verr


def reset_couleur_cases_rouges( 
        canvas: tk.Canvas, 
        cases: list[dict[str, int]]
    ) -> None:
    
    for case in cases:
        case_vide: int = case["case_vide"]
        couleur_fond: str = canvas.itemcget(
            tagOrId=case_vide, 
            option="fill"
        )
        if couleur_fond == COULEUR_CASE_PROBLEME_VERR:
            canvas.itemconfig(
                tagOrId=case_vide, 
                fill=COULEUR_CASE_VERR)
            
        elif couleur_fond == COULEUR_CASE_PROBLEME:
            if "case_aide" in canvas.gettags(case_vide):
                canvas.itemconfig(tagOrId=case_vide, fill=COULEUR_CASE_AIDE) 
            else:
                canvas.itemconfig(tagOrId=case_vide, fill=COULEUR_CASE)


def reset_couleur_contraintes(
        canvas: tk.Canvas, 
        cases: list[dict[str, int]]
    ) -> None:
    
    for case in cases:
        case_vide: int = case["case_vide"]
        couleur_fond: str = canvas.itemcget(
            tagOrId=case_vide, 
            option="fill"
        )
        if couleur_fond == COULEUR_CASE_CONTRAINTE:
            if "case_aide" in canvas.gettags(case_vide):
                canvas.itemconfig(
                    tagOrId=case_vide, 
                    fill=COULEUR_CASE_AIDE
                )
            else:
                canvas.itemconfig(
                    tagOrId=case_vide, 
                    fill=COULEUR_CASE
                )     
        elif couleur_fond == COULEUR_CASE_CONTRAINTE_AIDE:
            canvas.itemconfig(
                tagOrId=case_vide, 
                fill=COULEUR_CASE_AIDE
            )
        elif couleur_fond == COULEUR_CASE_CONTRAINTE_PROBLEME:
            canvas.itemconfig(
                tagOrId=case_vide, 
                fill=COULEUR_CASE_PROBLEME
            )
        elif couleur_fond == COULEUR_CASE_CONTRAINTE_VERR:
            canvas.itemconfig(
                tagOrId=case_vide, 
                fill=COULEUR_CASE_VERR
            )
        elif couleur_fond == COULEUR_CASE_CONTRAINTE_PROBLEME_VERR:
            canvas.itemconfig(
                tagOrId=case_vide, 
                fill=COULEUR_CASE_PROBLEME_VERR
            )


def partie_terminee(
        canvas: tk.Canvas, 
        cases: list[dict[str, int]], 
        tags_page_jeu: dict[str, str], 
        difficulte: int, 
        type_grille: str
    ) -> None:
    
    for case in cases:
        case_vide: int = case["case_vide"]
        texte: int = case["texte"]
        canvas.itemconfig(
            tagOrId=case_vide, 
            fill=COULEUR_CASE_PARTIE_TERMINEE, 
            state=tk.DISABLED
        )
        canvas.itemconfig(
            tagOrId=texte, 
            state=tk.DISABLED
        )
    tag_principal: str = tags_page_jeu["principal"]
    tag_aide: str = tags_page_jeu["aide"]
    tag_sauv: str = tags_page_jeu["sauvegarde"]
    desactiver_widget(
        canvas=canvas, 
        tags_ou_ids=[tag_aide, tag_sauv]
    )
    canvas.create_text(
        (LARGEUR_PIXEL_FENETRE // 2, HAUTEUR_PIXEL_FENETRE - 50), 
        anchor=tk.CENTER, 
        font=("Bell MT", 30, "bold"), 
        text="Grille terminée !", 
        tags=tag_principal
    )
    nb_partie_terminee: int = compter_parties_terminees()
    cases_verr: list[dict[str, int]] = trouver_cases_verrouillee(
        canvas=canvas, 
        cases=cases
    )
    nb_case_cote: int = int(math.sqrt(len(cases)))
    grille_depart: list[list[str]] = []
    list_indice_case_verr: list[int] = []
    for i in range(nb_case_cote):
        rangee: list[str] = []
        for j in range(nb_case_cote):
            indice: int = i * nb_case_cote + j
            case: dict[str, int] = cases[indice]
            if case in cases_verr:
                valeur_case: str = canvas.itemcget(
                    tagOrId=case, 
                    option="text"
                )
                rangee.append(valeur_case)
                list_indice_case_verr.append(indice)
            else:
                rangee.append(0)
        grille_depart.append(rangee)
    grille_complete: list[list[int]] = renvoyer_grille(
        canvas=canvas, 
        cases=cases
    )
    for rangee in grille_complete:
        for valeur in rangee:
            valeur = str(valeur)
    date: datetime.datetime = datetime.datetime.now()
    date_str: str = "%02d/%02d/%04d - %02dh %02dmin %02ds" % \
        (date.day, date.month, date.year, date.hour, date.minute, date.second)
    sauvegarder(
        nom=f"Partie terminée n°{nb_partie_terminee + 1}", 
        grille_actuelle=grille_depart, 
        cases_verr_indices=list_indice_case_verr, 
        temps=243, 
        date=date_str, 
        difficulte=difficulte, 
        statut="terminee", 
        type_grille=type_grille, 
        grille_complete=grille_complete, 
        indices_cases_aide=[]
    )


def reset_focus_cases(
        canvas: tk.Canvas, 
        cases: list[dict[str, int]], 
        couleur_nombres_normale: str, 
        couleur_bordure_cases_normale: str, 
        tags_page_jeu: dict[str, str], 
        difficulte: int, 
        type_grille: str
    ) -> bool:

    canvas.unbind_all(sequence="<KeyPress>")
    canvas.delete("clavier_num")
    changer_couleur_nombres(
        canvas=canvas, 
        cases=cases, 
        couleur=couleur_nombres_normale
    )
    reset_couleur_contraintes(
        canvas=canvas, 
        cases=cases
    )
    for case in cases:
        case_vide: int = case["case_vide"]
        canvas.itemconfig(
            tagOrId=case_vide, 
            width=1, 
            outline=couleur_bordure_cases_normale
        )
        canvas.tag_lower(case_vide)
    list_coord, victoire = verification_cases_sudoku(
        canvas=canvas, 
        cases=cases
    )
    
    if victoire:
        partie_terminee(
            canvas=canvas, 
            cases=cases,
            tags_page_jeu=tags_page_jeu, 
            difficulte=difficulte, 
            type_grille=type_grille
        )
        return True
    
    afficher_conflits(
        canvas=canvas, 
        list_coord=list_coord, 
        cases=cases
    )
    return False


def verification_cases_sudoku(
        canvas: tk.Canvas, 
        cases: list[dict[str, int]]
    ) -> tuple[list[tuple[int, int]], bool]:
    
    grille: list[list[int]] = renvoyer_grille(
        canvas=canvas, 
        cases=cases
    )
    list_coord_nombres_identiques: list[tuple[int, int]] = \
        verification_sudoku_classique_complet(grille=grille)
    
    victoire: bool = False
    if len(list_coord_nombres_identiques) != 0:
        return list_coord_nombres_identiques, victoire
    else:
        for rangee in grille:
            for valeur in rangee:
                if valeur == 0:
                    return list_coord_nombres_identiques, victoire
        victoire: bool = True
        return list_coord_nombres_identiques, victoire


def afficher_conflits(
        canvas: tk.Canvas, 
        list_coord: list[tuple[int, int]], 
        cases: list[dict[str, int]], 
    ) -> None:
    
    reset_couleur_cases_rouges(
        canvas=canvas, 
        cases=cases
    )

    cases_verr: list[dict[str, int]] = trouver_cases_verrouillee(
        canvas=canvas, 
        cases=cases
    )

    nb_cases_cote: int = int(math.sqrt(len(cases)))
    for coord in list_coord:
        indice: int = coord[0] * nb_cases_cote + coord[1]
        case: dict[str, int] = cases[indice]
        case_vide: int = case["case_vide"]
        if case in cases_verr:
            canvas.itemconfig(
                tagOrId=case_vide,
                fill=COULEUR_CASE_PROBLEME_VERR
            )
        else:
            canvas.itemconfig(
                tagOrId=case_vide,
                fill=COULEUR_CASE_PROBLEME
            )


def afficher_contraintes(
        canvas: tk.Canvas, 
        case: dict[str, int], 
        cases: list[dict[str, int]]
    ) -> None:

    nb_cases_cote: int = int(math.sqrt(len(cases)))
    indice: int = cases.index(case)
    coord: tuple[int, int] = (indice // nb_cases_cote, indice % nb_cases_cote)
    list_coord_contraintes: list[tuple[int, int]] = afficher_contraintes_classique(coord=coord)
    list_indice_contraintes: list[int] = \
        [coord[0] * nb_cases_cote + coord[1] for coord in list_coord_contraintes]
    
    for indice in list_indice_contraintes:
        case_vide: int = cases[indice]["case_vide"]
        cases_verr: list[dict[str, int]] = trouver_cases_verrouillee(
            canvas=canvas, 
            cases=cases
        )
        list_coord_conflits: list[tuple[int, int]] = verification_cases_sudoku(
            canvas=canvas, 
            cases=cases
        )[0]
        list_indice_conflits: list[int] = \
            [coord[0] * nb_cases_cote + coord[1] for coord in list_coord_conflits]
            
        if cases[indice] in cases_verr:
            if indice in list_indice_conflits:
                canvas.itemconfig(
                    tagOrId=case_vide, 
                    fill=COULEUR_CASE_CONTRAINTE_PROBLEME_VERR
                )
            else:
                canvas.itemconfig(
                    tagOrId=case_vide, 
                    fill=COULEUR_CASE_CONTRAINTE_VERR
                )
        else:
            if indice in list_indice_conflits:
                canvas.itemconfig(
                    tagOrId=case_vide, 
                    fill=COULEUR_CASE_CONTRAINTE_PROBLEME
                )
            else:
                if "case_aide" in canvas.gettags(case_vide):
                    canvas.itemconfig(
                        tagOrId=case_vide, 
                        fill=COULEUR_CASE_CONTRAINTE_AIDE
                    )
                    
                else:
                    canvas.itemconfig(
                        tagOrId=case_vide, 
                        fill=COULEUR_CASE_CONTRAINTE
                    )

def changer_couleur_nombres(
        canvas: tk.Canvas, 
        cases: list[dict[str, int]], 
        couleur: str, 
        nombre: str | None = None
    ) -> None:

    for case in cases:
        texte: int = case["texte"]
        if nombre is not None and canvas.itemcget(
            tagOrId=texte, 
            option="text"
        ) == nombre:
            canvas.itemconfig(
                tagOrId=texte, 
                fill=couleur
            )
        if nombre is None:
            canvas.itemconfig(
            tagOrId=texte, 
            fill=couleur
        )


def montrer_nombre(
        canvas: tk.Canvas, 
        cases: list[dict[str, int]], 
        nombre: str, 
        couleur_normale: str, 
        couleur_indication: str
    ) -> None:

    changer_couleur_nombres(
        canvas=canvas, 
        cases=cases, 
        couleur=couleur_normale
    )
    changer_couleur_nombres(
        canvas=canvas, 
        cases=cases, 
        nombre=nombre, 
        couleur=couleur_indication
    )


def modifier_valeur_case_grille(
        event, 
        canvas: tk.Canvas, 
        case: dict[str, int], 
        valeur_max: int, 
        cases: list[dict[str, int]], 
        couleur_nombres_normale: str, 
        couleur_nombres_indication: str, 
        couleur_bordure_cases_normale: str, 
        tags_page_jeu: dict[str, str], 
        difficulte: int, 
        type_grille: str
    ) -> None:
    
    texte: int = case["texte"]
    nombre_actuel: str = canvas.itemcget(
        tagOrId=texte, 
        option="text"
    )
    if len(event.char) > 0 and event.char in "123456789" and \
        int(nombre_actuel + event.char) <= valeur_max:
        nouveau_nombre: str = nombre_actuel + event.char
        canvas.itemconfig(
            tagOrId=texte, 
            text=nouveau_nombre
        )
        montrer_nombre(
            canvas=canvas, 
            cases=cases, 
            nombre=nouveau_nombre, 
            couleur_normale=couleur_nombres_normale, 
            couleur_indication=couleur_nombres_indication
        )
    elif event.keysym in ["Return", "Escape"]:
        reset_focus_cases(
            canvas=canvas, 
            cases=cases, 
            couleur_nombres_normale=couleur_nombres_normale, 
            couleur_bordure_cases_normale=couleur_bordure_cases_normale, 
            tags_page_jeu=tags_page_jeu, 
            difficulte=difficulte, 
            type_grille=type_grille
        )
    elif len(nombre_actuel) > 0:
        if event.char == "0" and int(nombre_actuel + event.char) <= valeur_max:
            nouveau_nombre: str = nombre_actuel + event.char
            canvas.itemconfig(
                tagOrId=texte, 
                text=nouveau_nombre
            )
            montrer_nombre(
                canvas=canvas, 
                cases=cases, 
                nombre=nouveau_nombre, 
                couleur_normale=couleur_nombres_normale, 
                couleur_indication=couleur_nombres_indication
            )
        elif event.keysym in ["BackSpace", "Delete"]:
            nouveau_nombre: str = nombre_actuel[:-1]
            canvas.itemconfig(
                tagOrId=texte, 
                text=nouveau_nombre
            )
            if len(nouveau_nombre) > 0:
                montrer_nombre(
                    canvas=canvas, 
                    cases=cases, 
                    nombre=nouveau_nombre, 
                    couleur_normale=couleur_nombres_normale, 
                    couleur_indication=couleur_nombres_indication
                )
            else:
                changer_couleur_nombres(
                    canvas=canvas, 
                    cases=cases, 
                    couleur=couleur_nombres_normale
                )


def modifier_valeur_case_clavier_num(
        canvas: tk.Canvas, 
        case: dict[str, int], 
        cases: list[dict[str, int]], 
        valeur_max: int, 
        valeur: str, 
        couleur_nombres_normale: str, 
        couleur_nombres_indication: str
    ) -> None:
    
    texte: int = case["texte"]
    nombre_actuel: str = canvas.itemcget(
        tagOrId=texte, 
        option="text"
    )
    if valeur in "123456789" and int(nombre_actuel + valeur) <= valeur_max:
        nouveau_nombre: str = nombre_actuel + valeur
        canvas.itemconfig(
            tagOrId=texte, 
            text=nouveau_nombre
        )
        montrer_nombre(
            canvas=canvas, 
            cases=cases, 
            nombre=nouveau_nombre, 
            couleur_normale=couleur_nombres_normale, 
            couleur_indication=couleur_nombres_indication
        )
    elif valeur == "0" and int(nombre_actuel + valeur) <= valeur_max \
        and nombre_actuel != "":
        nouveau_nombre: str = nombre_actuel + valeur
        canvas.itemconfig(
            tagOrId=texte, 
            text=nouveau_nombre
        )
        montrer_nombre(
            canvas=canvas, 
            cases=cases, 
            nombre=nouveau_nombre, 
            couleur_normale=couleur_nombres_normale, 
            couleur_indication=couleur_nombres_indication
        )
    elif valeur == "suppr":
        nouveau_nombre: str = nombre_actuel[:-1]
        canvas.itemconfig(
            tagOrId=texte, 
            text=nouveau_nombre
        )
        if len(nouveau_nombre) > 0:
            montrer_nombre(
                canvas=canvas, 
                cases=cases, 
                nombre=nouveau_nombre, 
                couleur_normale=couleur_nombres_normale, 
                couleur_indication=couleur_nombres_indication
            )
        else:
            changer_couleur_nombres(
                canvas=canvas, 
                cases=cases, 
                couleur=couleur_nombres_normale
            )


def creer_clavier_numerique(
        canvas: tk.Canvas, 
        coord: tuple[int, int], 
        largeur: int, 
        hauteur: int, 
        case: dict[str, int], 
        cases: list[dict[str, int]], 
        valeur_max: int, 
        couleur_nombres_normale: str, 
        couleur_nombres_indication: str,
        action=None
    ) -> dict[str, dict[str, dict[str, tk.Button | int]] | int]:

    largeur_bouton: int = largeur // 3
    hauteur_bouton: int = hauteur // 4

    PARAMAS_BOUTON: dict[str, str | tuple[str, int]] = {
        "bg" : "#ffffff", 
        "fg" : "#000000", 
        "font" : ("Century", 12), 
    }

    TAG: str = "clavier_num"
    ANCHOR = tk.NW
    FUNC = modifier_valeur_case_clavier_num
    if action is not None:
        FUNC = lambda valeur, **_: action(valeur)

    boutons: dict[str, tuple[tk.Button, int]] = {}

    bouton7: tk.Button = tk.Button(
        master=canvas, 
        command=lambda case=case: FUNC(
            canvas=canvas, 
            case=case, 
            valeur_max=valeur_max, 
            valeur="7", 
            cases=cases, 
            couleur_nombres_normale=couleur_nombres_normale, 
            couleur_nombres_indication=couleur_nombres_indication
        ), 
        text="7", 
        **PARAMAS_BOUTON
    )

    window7: int = canvas.create_window(
        coord, 
        tags=TAG, 
        anchor=ANCHOR, 
        width=largeur_bouton, 
        height=hauteur_bouton, window=bouton7
    )
    
    boutons["bouton7"] = {"bouton" : bouton7, "fenetre" : window7}

    bouton8: tk.Button = tk.Button(
        master=canvas, 
        command=lambda case=case: FUNC(
            canvas=canvas, 
            case=case, 
            valeur_max=valeur_max, 
            valeur="8", 
            cases=cases, 
            couleur_nombres_normale=couleur_nombres_normale, 
            couleur_nombres_indication=couleur_nombres_indication
        ),
        text="8", 
        **PARAMAS_BOUTON
    )

    window8: int = canvas.create_window(
        (coord[0] + largeur_bouton, coord[1]), 
        tags=TAG, 
        anchor=ANCHOR, 
        width=largeur_bouton, 
        height=hauteur_bouton, 
        window=bouton8
    )

    boutons["bouton8"] = {"bouton" : bouton8, "fenetre" : window8}
    
    bouton9: tk.Button = tk.Button(
        master=canvas, 
        command=lambda case=case: FUNC(
            canvas=canvas, 
            case=case, 
            valeur_max=valeur_max, 
            valeur="9", 
            cases=cases, 
            couleur_nombres_normale=couleur_nombres_normale, 
            couleur_nombres_indication=couleur_nombres_indication
        ),
        text="9", 
        **PARAMAS_BOUTON
    )

    window9: int = canvas.create_window(
        (coord[0] + 2 *largeur_bouton, coord[1]), 
        tags=TAG, 
        anchor=ANCHOR, 
        width=largeur_bouton, 
        height=hauteur_bouton, 
        window=bouton9
    )

    boutons["bouton9"] = {"bouton" : bouton9, "fenetre" : window9}
    
    bouton4: tk.Button = tk.Button(
        master=canvas, 
        command=lambda case=case: FUNC(
            canvas=canvas, 
            case=case, 
            valeur_max=valeur_max, 
            valeur="4", 
            cases=cases, 
            couleur_nombres_normale=couleur_nombres_normale, 
            couleur_nombres_indication=couleur_nombres_indication
        ),
        text="4", 
        **PARAMAS_BOUTON
    )
    
    window4: int = canvas.create_window(
        (coord[0], coord[1] + hauteur_bouton), 
        tags=TAG, 
        anchor=ANCHOR, 
        width=largeur_bouton, 
        height=hauteur_bouton, 
        window=bouton4
    )

    boutons["bouton4"] = {"bouton" : bouton4, "fenetre" : window4}
    
    bouton5: tk.Button = tk.Button(
        master=canvas, 
        command=lambda case=case: FUNC(
            canvas=canvas, 
            case=case, 
            valeur_max=valeur_max, 
            valeur="5", 
            cases=cases, 
            couleur_nombres_normale=couleur_nombres_normale, 
            couleur_nombres_indication=couleur_nombres_indication
        ),
        text="5", 
        **PARAMAS_BOUTON
    )

    window5: int = canvas.create_window(
        (coord[0] + largeur_bouton, coord[1] + hauteur_bouton), 
        tags=TAG, 
        anchor=ANCHOR, 
        width=largeur_bouton, 
        height=hauteur_bouton, 
        window=bouton5
    )

    boutons["bouton5"] = {"bouton" : bouton5, "fenetre" : window5}

    bouton6: tk.Button = tk.Button(
        master=canvas, 
        command=lambda case=case: FUNC(
            canvas=canvas, 
            case=case, 
            valeur_max=valeur_max, 
            valeur="6", 
            cases=cases, 
            couleur_nombres_normale=couleur_nombres_normale, 
            couleur_nombres_indication=couleur_nombres_indication
        ),
        text="6", 
        **PARAMAS_BOUTON
    )

    window6: int = canvas.create_window(
        (coord[0] + 2 * largeur_bouton, coord[1] + hauteur_bouton), 
        tags=TAG, 
        anchor=ANCHOR, 
        width=largeur_bouton, 
        height=hauteur_bouton, 
        window=bouton6
    )

    boutons["bouton6"] = {"bouton" : bouton6, "fenetre" : window6}

    bouton1: tk.Button = tk.Button(
        master=canvas, 
        command=lambda case=case: FUNC(
            canvas=canvas, 
            case=case, 
            valeur_max=valeur_max, 
            valeur="1", 
            cases=cases, 
            couleur_nombres_normale=couleur_nombres_normale, 
            couleur_nombres_indication=couleur_nombres_indication
        ),
        text="1", 
        **PARAMAS_BOUTON
    )

    window1: int = canvas.create_window(
        (coord[0], coord[1] + 2 * hauteur_bouton), 
        tags=TAG, 
        anchor=ANCHOR, 
        width=largeur_bouton, 
        height=hauteur_bouton, 
        window=bouton1
    )

    boutons["bouton1"] = {"bouton" : bouton1, "fenetre" : window1}

    bouton2: tk.Button = tk.Button(
        master=canvas, 
        command=lambda case=case: FUNC(
            canvas=canvas, 
            case=case, 
            valeur_max=valeur_max, 
            valeur="2", 
            cases=cases, 
            couleur_nombres_normale=couleur_nombres_normale, 
            couleur_nombres_indication=couleur_nombres_indication
        ),
        text="2", 
        **PARAMAS_BOUTON
    )

    window2: int = canvas.create_window(
        (coord[0] + largeur_bouton, coord[1] + 2 * hauteur_bouton), 
        tags=TAG, 
        anchor=ANCHOR, 
        width=largeur_bouton, 
        height=hauteur_bouton, 
        window=bouton2
    )

    boutons["bouton2"] = {"bouton" : bouton2, "fenetre" : window2}

    bouton3: tk.Button = tk.Button(
        master=canvas, 
        command=lambda case=case: FUNC(
            canvas=canvas, 
            case=case, 
            valeur_max=valeur_max, 
            valeur="3", 
            cases=cases, 
            couleur_nombres_normale=couleur_nombres_normale, 
            couleur_nombres_indication=couleur_nombres_indication
        ),
        text="3", 
        **PARAMAS_BOUTON
    )

    window3: int = canvas.create_window(
        (coord[0] + 2 * largeur_bouton, coord[1] + 2 * hauteur_bouton),  
        tags=TAG, 
        anchor=ANCHOR, 
        width=largeur_bouton, 
        height=hauteur_bouton, 
        window=bouton3
    )

    boutons["bouton3"] = {"bouton" : bouton3, "fenetre" : window3}

    bouton0: tk.Button = tk.Button(
        master=canvas, 
        command=lambda case=case: FUNC(
            canvas=canvas, 
            case=case, 
            valeur_max=valeur_max, 
            valeur="0", 
            cases=cases, 
            couleur_nombres_normale=couleur_nombres_normale, 
            couleur_nombres_indication=couleur_nombres_indication
        ),
        text="0", 
        **PARAMAS_BOUTON
    )

    window0: int = canvas.create_window(
        (coord[0], coord[1] + 3 * hauteur_bouton), 
        tags=TAG, 
        anchor=ANCHOR, 
        width=largeur_bouton, 
        height=hauteur_bouton, 
        window=bouton0
    )

    boutons["bouton0"] = {"bouton" : bouton0, "fenetre" : window0}

    bouton_suppr: tk.Button = tk.Button(
        master=canvas, 
        command=lambda case=case: FUNC(
            canvas=canvas, 
            case=case, 
            valeur_max=valeur_max, 
            valeur="suppr", 
            cases=cases, 
            couleur_nombres_normale=couleur_nombres_normale, 
            couleur_nombres_indication=couleur_nombres_indication
        ),
        text="Suppr", 
        **PARAMAS_BOUTON
    )

    window_suppr: int = canvas.create_window(
        (coord[0] + largeur_bouton, coord[1] + 3 * hauteur_bouton), 
        tags=TAG, 
        anchor=ANCHOR, 
        width=2 * largeur_bouton, 
        height=hauteur_bouton, 
        window=bouton_suppr
    )

    boutons["bouton_suppr"] = {"bouton" : bouton_suppr, "fenetre" : window_suppr}

    COULEUR_CADRE: str = "#000000"
    EPAISSEUR_CADRE: int = 3

    cadre: int = canvas.create_rectangle(
        ((coord[0] - EPAISSEUR_CADRE, coord[1] - EPAISSEUR_CADRE), 
         (coord[0] + 3 * largeur_bouton + EPAISSEUR_CADRE - 1, 
          coord[1] + 4 * hauteur_bouton + EPAISSEUR_CADRE - 1)), 
        fill=COULEUR_CADRE, 
        outline="", 
        tags=TAG
    )
    
    return {"boutons" : boutons, "cadre" : cadre}


def entree_focus_case(
        canvas: tk.Canvas, 
        case: dict[str, int], 
        valeur_max: int, 
        cases: list[dict[str, int]], 
        couleur_nombres_normale: str, 
        couleur_bordure_cases_normale: str, 
        tags_page_jeu: dict[str, str], 
        difficulte: int, 
        type_grille: str
    ) -> None:
    
    case_vide: int = case["case_vide"]
    texte: int = case["texte"]

    partie_terminee: bool = reset_focus_cases(
        canvas=canvas, 
        cases=cases, 
        couleur_nombres_normale=couleur_nombres_normale, 
        couleur_bordure_cases_normale=couleur_bordure_cases_normale, 
        tags_page_jeu=tags_page_jeu, 
        difficulte=difficulte, 
        type_grille=type_grille
    )

    if partie_terminee:
        return

    afficher_contraintes(
        canvas=canvas, 
        case=case, 
        cases=cases
    )

    COULEUR_INDICATION: str = "#3185ED"

    canvas.tag_raise(case_vide)
    canvas.tag_raise(texte)
    canvas.itemconfig(
        tagOrId=case_vide, 
        width=4, 
        outline=COULEUR_INDICATION
    )

    LARGEUR_CLAVIER_NUM: int = 250
    HAUTEUR_CLAVIER_NUM: int = 400
    creer_clavier_numerique(
        canvas=canvas, 
        coord=(LARGEUR_PIXEL_FENETRE - 300, 150), 
        largeur=LARGEUR_CLAVIER_NUM, 
        hauteur=HAUTEUR_CLAVIER_NUM, 
        case=case, 
        valeur_max=valeur_max, 
        cases=cases, 
        couleur_nombres_normale=couleur_nombres_normale, 
        couleur_nombres_indication=COULEUR_INDICATION
    )
    
    canvas.bind_all(
        sequence="<KeyPress>", 
        func=lambda event: modifier_valeur_case_grille(
            event, 
            canvas=canvas, 
            case=case,
            valeur_max=valeur_max, 
            cases=cases, 
            couleur_nombres_normale=couleur_nombres_normale, 
            couleur_nombres_indication=COULEUR_INDICATION, 
            couleur_bordure_cases_normale=couleur_bordure_cases_normale, 
            tags_page_jeu=tags_page_jeu, 
            difficulte=difficulte, 
            type_grille=type_grille
        )
    )
    

def creer_case(
        canvas: tk.Canvas, 
        tag: str, 
        coord: tuple[int, int], 
        longueur_cote: int, 
        couleur_case: str, 
        couleur_bordure: str, 
        couleur_texte: str
    ) -> dict[str, int]:

    case_vide: int = canvas.create_rectangle(
        (coord, (coord[0] + longueur_cote, coord[1] + longueur_cote)),
        fill=couleur_case, 
        outline=couleur_bordure, 
        width=1, 
        tags=tag
    )

    texte: int = canvas.create_text(
        (coord[0] + longueur_cote // 2, coord[1] + longueur_cote // 2),
        anchor=tk.CENTER, 
        font=("Century", int(1 / 3  * longueur_cote)), 
        fill=couleur_texte, 
        tags=tag, 
        text=""
    )

    return {"case_vide" : case_vide, "texte" : texte}


def creer_grille_sudoku(
        canvas: tk.Canvas, 
        tags_page_jeu: dict[str, str], 
        coord: tuple[int, int], 
        nb_case_cote: int, 
        longueur_cote_case: int, 
        nb_carre_cote: int, 
        couleur_cases: str, 
        couleur_bordure_cases: str, 
        couleur_textes: str, 
        difficulte: int
    ) -> dict[str, list[dict[str, int]] | list[int]]:
    
    cases: list[dict[str, int]] = []
    for rangee in range(nb_case_cote):
        for colonne in range(nb_case_cote):
            x_case: int = coord[0] + colonne * longueur_cote_case
            y_case: int = coord[1] + rangee * longueur_cote_case
            cases.append(
                creer_case(
                    canvas=canvas, 
                    tag=tags_page_jeu["principal"], 
                    coord=(x_case, y_case), 
                    longueur_cote=longueur_cote_case, 
                    couleur_case=couleur_cases, 
                    couleur_bordure=couleur_bordure_cases, 
                    couleur_texte=couleur_textes
                )
            )  
    
    carres: list[int] = []
    if nb_case_cote % nb_carre_cote == 0:
        longueur_cote_carre = longueur_cote_case * nb_case_cote // nb_carre_cote
        for i in range(nb_carre_cote):
            for j in range(nb_carre_cote):
                x_carre_1: int = coord[0] + longueur_cote_carre * i
                y_carre_2: int = coord[1] + longueur_cote_carre * j
                carres.append(
                    canvas.create_rectangle(
                        ((x_carre_1, y_carre_2), 
                         (x_carre_1 + longueur_cote_carre, y_carre_2 + longueur_cote_carre)),
                        fill="", 
                        width=3, 
                        tags=tags_page_jeu["principal"], 
                        outline=couleur_bordure_cases
                    )
                )
                
    sequence: str = "<Button-1>"
    FUNC = entree_focus_case
    for case in cases:
        case_vide: int = case["case_vide"]
        texte: int = case["texte"]
        canvas.tag_bind(
            tagOrId=case_vide, 
            sequence=sequence, 
            func=lambda event, case=case: FUNC(
                canvas=canvas, 
                case=case, 
                valeur_max=nb_case_cote, 
                cases=cases, 
                couleur_nombres_normale=couleur_textes, 
                couleur_bordure_cases_normale=couleur_bordure_cases, 
                tags_page_jeu=tags_page_jeu, 
                difficulte=difficulte, 
                type_grille="sudoku"
            )
        )
        canvas.tag_bind(
            tagOrId=texte, 
            sequence=sequence, 
            func=lambda event, case=case: FUNC(
                canvas=canvas, 
                case=case, 
                valeur_max=nb_case_cote, 
                cases=cases, 
                couleur_nombres_normale=couleur_textes, 
                couleur_bordure_cases_normale=couleur_bordure_cases, 
                tags_page_jeu=tags_page_jeu, 
                difficulte=difficulte, 
                type_grille="sudoku"
            )
        )
        
    return {"cases" : cases, "carres" : carres}


def remplir_grille_sudoku_GUI(
        canvas: tk.Canvas, 
        cases: list[dict[str, int]], 
        grille_valeur: list[list[int]], 
        indices_cases_verr: list[int] = None
    ) -> None:
    
    for rangee in range(len(grille_valeur)):
        for colonne in range(len(grille_valeur[0])):
            if grille_valeur[rangee][colonne] != 0:
                indice: int = rangee * len(grille_valeur[0]) + colonne
                case: tuple[int] = cases[indice]
                case_vide: int = case["case_vide"]
                texte: int = case["texte"]
                if indices_cases_verr is None or indice in indices_cases_verr:
                    desactiver_widget(
                        canvas=canvas, 
                        tags_ou_ids=[case_vide, texte]
                    )
                    canvas.itemconfig(
                        tagOrId=case_vide, 
                        fill=COULEUR_CASE_VERR
                    )
                canvas.itemconfig(
                    tagOrId=texte, 
                    text=grille_valeur[rangee][colonne]
                )

def remplir_grille_sudoku_GUI_debut(
        canvas: tk.Canvas, 
        cases: list[dict[str, int]], 
        grille_valeur: list[list[int]],
    ) -> None:
    
    for rangee in range(len(grille_valeur)):
        for colonne in range(len(grille_valeur[0])):
            if grille_valeur[rangee][colonne] != 0:
                case: tuple[int] = cases[rangee * len(grille_valeur[0]) + colonne]
                case_vide: int = case["case_vide"]
                texte: int = case["texte"]
                desactiver_widget(
                    canvas=canvas, 
                    tags_ou_ids=[case_vide, texte]
                )
                canvas.itemconfig(
                    tagOrId=case_vide, 
                    fill=COULEUR_CASE_VERR
                )
                canvas.itemconfig(
                    tagOrId=texte, 
                    text=grille_valeur[rangee][colonne]
                )


def remplir_grille_sudoku_GUI_en_cours(
        canvas: tk.Canvas, 
        cases: list[dict[str, int]], 
        grille_valeur: list[list[int]], 
        indices_cases_verr: list[int],
        indices_cases_aide: list[int] = None
    ) -> None:
    
    if indices_cases_aide is None:
        indices_cases_aide = []

    for rangee in range(len(grille_valeur)):
        for colonne in range(len(grille_valeur[0])):
            if grille_valeur[rangee][colonne] != 0:
                indice: int = rangee * len(grille_valeur[0]) + colonne
                case: tuple[int] = cases[indice]
                case_vide: int = case["case_vide"]
                texte: int = case["texte"]
                if indice in indices_cases_verr:
                    desactiver_widget(
                        canvas=canvas, 
                        tags_ou_ids=[case_vide, texte]
                    )
                    canvas.itemconfig(
                        tagOrId=case_vide, 
                        fill=COULEUR_CASE_VERR
                    )
                elif indice in indices_cases_aide:
                    canvas.itemconfig(
                        tagOrId=case_vide, 
                        fill=COULEUR_CASE_AIDE
                    )
                    canvas.addtag_withtag("case_aide", case_vide)
                    
                canvas.itemconfig(
                    tagOrId=texte, 
                    text=grille_valeur[rangee][colonne]
                )


def interagir_barre_sauv(
        event, 
        canvas: tk.Canvas, 
        tag: str, 
        nom_sauv: str,
        grille_complete, 
        cases: list[dict[str, int]], 
        cases_verr: list[dict[str, int]],
        indices_cases_aide: list[int],
        temps: int, 
        page: list[str | int], 
        type_grille: str, 
        difficulte: int
    ) -> None:
    
    if event.keysym in ["Return", "Escape"]:
        cases_vides_verr: list[int] = [case["case_vide"] for case in cases_verr]
        textes_verr: list[int] = [case["texte"] for case in cases_verr]
        if event.keysym == "Return":
            if nom_sauv == "":
                nom_sauv = "Aucun nom"
            grille: list[list[int]] = []
            nombre_cases_cote_grille: int = int(math.sqrt(len(cases)))
            for i in range(nombre_cases_cote_grille):
                rangee: list[int] = []
                for j in range(nombre_cases_cote_grille):
                    indice: int = i * nombre_cases_cote_grille + j
                    texte: str = canvas.itemcget(
                        tagOrId=cases[indice]["texte"], 
                        option="text"
                    )
                    rangee.append(texte)
                grille.append(rangee)
            cases_verr_indices: list[int] = [cases.index(case) for case in cases if case in cases_verr]
            date: datetime.datetime = datetime.datetime.now()
            date_str: str = "%02d/%02d/%04d - %02dh %02dmin %02ds" % \
                (date.day, date.month, date.year, date.hour, date.minute, date.second)
            sauvegarder(
                nom=nom_sauv, 
                grille_actuelle=grille,
                grille_complete= grille_complete,
                cases_verr_indices=cases_verr_indices, 
                indices_cases_aide=indices_cases_aide,
                temps=temps, 
                date=date_str, 
                type_grille=type_grille, 
                statut="en_cours", 
                difficulte=difficulte
            )
        canvas.delete(tag)
        activer_widget(
            canvas=canvas, 
            tags_ou_ids=page
        )
        desactiver_widget(
            canvas=canvas, 
            tags_ou_ids=cases_vides_verr + textes_verr
        )


def barre_entree_sauv(
        canvas: tk.Canvas, 
        largeur: int, 
        hauteur: int, 
        epaisseur_cadre: int, 
        page: list[str | int], 
        cases: list[dict[str, int]], 
        grille_complete : list[list[int]],
        temps: int, 
        difficulte: int, 
        tag_barre_sauv: str, 
        type_grille: str, 
        couleur_nombres_normale: str, 
        couleur_bordure_cases_normale: str, 
        tags_page_jeu: dict[str, str],
        indices_cases_aide: list[int]
    ) -> dict[str, int | tk.Entry]:
    
    cases_verr: list[dict[str, int]] = trouver_cases_verrouillee(
        canvas=canvas, 
        cases=cases
    )
    desactiver_widget(
        canvas=canvas, 
        tags_ou_ids=page
    )
    reset_focus_cases(
        canvas=canvas, 
        cases=cases, 
        couleur_nombres_normale=couleur_nombres_normale, 
        couleur_bordure_cases_normale=couleur_bordure_cases_normale, 
        tags_page_jeu=tags_page_jeu, 
        difficulte=difficulte, 
        type_grille=type_grille
    )

    x_cadre: int = (LARGEUR_PIXEL_FENETRE - largeur) // 2
    y_cadre: int = (HAUTEUR_PIXEL_FENETRE - hauteur) // 2
    x_fenetre: int = x_cadre + epaisseur_cadre
    y_fenetre: int = y_cadre + epaisseur_cadre
    largeur_fenetre: int = largeur - 2 * epaisseur_cadre
    hauteur_fenetre: int = hauteur - 2 * epaisseur_cadre

    
    cadre: int = creer_cadre(
        canvas=canvas, 
        coord=(x_cadre, y_cadre), 
        largeur=largeur, 
        hauteur=hauteur, 
        couleur="#3C3936", 
        rayon_coins=epaisseur_cadre, 
        tag=tag_barre_sauv
    )
    
    entree: tk.Entry = tk.Entry(
        master=canvas, 
        justify="center", 
        font=("Century", int(1 / 4  * hauteur))
    )

    fenetre: int = canvas.create_window(
        (x_fenetre, y_fenetre), 
        width=largeur_fenetre, 
        height=hauteur_fenetre, 
        window=entree, 
        tags=tag_barre_sauv, 
        anchor=tk.NW
    )
    
    

    canvas.bind_all(
        sequence="<KeyPress>", 
        func=lambda event: interagir_barre_sauv(
            event, 
            canvas=canvas, 
            tag=tag_barre_sauv, 
            nom_sauv=entree.get(), 
            grille_complete=grille_complete,
            cases=cases, 
            cases_verr=cases_verr, 
            indices_cases_aide=indices_cases_aide,
            temps=temps, 
            difficulte=difficulte, 
            page=page, 
            type_grille=type_grille
        )
    )

    return {"fenetre" : fenetre, "entree" : entree, "cadre" : cadre}


def creer_bouton_rect(
        canvas: tk.Canvas, 
        coord: tuple[int, int], 
        largeur: int, 
        hauteur: int, 
        tag: str, 
        texte: str, 
        couleur_fond: str, 
        couleur_texte: str, 
        epaisseur_bordure: int, 
        couleur_bordure: str, 
        police: tuple[str | int, ...]
    ) -> dict[str, list[int] | int]:
    
    bordure: list[int] = creer_cadre(
        canvas=canvas, 
        coord=coord, 
        largeur=largeur, 
        hauteur=hauteur, 
        couleur=couleur_bordure, 
        rayon_coins=epaisseur_bordure, 
        tag=tag
    )
    
    x_fond: int = coord[0] + epaisseur_bordure
    y_fond: int = coord[1] + epaisseur_bordure  
    largeur_fond: int = largeur - 2 * epaisseur_bordure
    hauteur_fond: int = hauteur - 2 * epaisseur_bordure
    fond: int = canvas.create_rectangle(
        (x_fond, y_fond), 
        (x_fond + largeur_fond, y_fond + hauteur_fond), 
        fill=couleur_fond, 
        outline=couleur_fond, 
        tags=tag
    )
    
    if texte != "":
        texte_bouton: int = canvas.create_text(
            (coord[0] + largeur // 2, coord[1] + hauteur // 2), 
            text=texte, 
            font=police, 
            anchor=tk.CENTER, 
            fill=couleur_texte, 
            tags=tag
        )
        
    return {"fond" : fond, "bordure" : bordure, "texte" : texte_bouton}


def creer_fiche_sauv(
        canvas: tk.Canvas, 
        coord: tuple[int, int], 
        largeur: int, 
        hauteur: int, 
        tag: str, 
        nom_sauv: str, 
        date: str, 
        temps: int,
        difficulte: int,
        type_grille: str, 
        statut: str,
        couleur_fond: str, 
        couleur_texte: str, 
        epaisseur_bordure_fiche: int, 
        epaisseur_bordure_boutons: int, 
        couleur_bordure: str, 
        style_police_texte: str, 
        style_police_boutons: str
    ) -> dict[str, dict[str, list[int] | dict[str, int]] | dict[str, list[int] | int]]:
    
    bordure: list[int] = creer_cadre(
        canvas=canvas, 
        coord=coord, 
        largeur=largeur, 
        hauteur=hauteur, 
        couleur=couleur_bordure, 
        rayon_coins=epaisseur_bordure_fiche, 
        tag=tag
    )
    
    x_fond: int = coord[0] + epaisseur_bordure_fiche
    y_fond: int = coord[1] + epaisseur_bordure_fiche  
    largeur_fond: int = largeur - 2 * epaisseur_bordure_fiche
    hauteur_fond: int = hauteur - 2 * epaisseur_bordure_fiche
    fond: int = canvas.create_rectangle(
        ((x_fond, y_fond), (x_fond + largeur_fond, y_fond + hauteur_fond)), 
        fill=couleur_fond, 
        tags=tag, 
        outline=couleur_fond
    )
    
    textes: dict[str, int] = {}

    x_textes: int = coord[0] + epaisseur_bordure_fiche + 10
    ecart_vertical: int =  hauteur_fond // 8 
    taille_police_nom: int = hauteur_fond // 6 

    if len(nom_sauv) > 20:
        nom_sauv = nom_sauv[:20] + "..."

    textes["nom_sauvegarde"] = \
        canvas.create_text(
            (x_textes, 
             coord[1] + epaisseur_bordure_fiche + ecart_vertical), 
            anchor=tk.NW, 
            fill=couleur_texte, 
            font=(style_police_texte, taille_police_nom), 
            text=nom_sauv
        )

    taille_police_type: int = hauteur_fond // 10

    if difficulte == 4:
        difficulte_str: str = "très difficile"
    elif difficulte == 3:
        difficulte_str: str = "difficile"
    elif difficulte == 2:
        difficulte_str: str = "moyen"
    elif difficulte == 1:
        difficulte_str: str = "facile"
    else:
        difficulte_str: str = "difficulté inconnue"

    textes["type_grille"] = \
        canvas.create_text(
            (x_textes, 
             coord[1] + epaisseur_bordure_fiche + 2 * ecart_vertical + taille_police_nom), 
            anchor=tk.NW, 
            fill=couleur_texte, 
            font=(style_police_texte, taille_police_type), 
            text=f"{type_grille.lower().capitalize()} {difficulte_str}"
        )
    
    taille_police_statut: int = hauteur_fond // 10

    if statut == "terminee":

        textes["statut"] = \
            canvas.create_text(
                (x_textes, 
                 coord[1] + epaisseur_bordure_fiche + 3 * ecart_vertical + \
                    taille_police_nom + taille_police_type), 
                anchor=tk.NW, 
                fill=couleur_texte, 
                font=(style_police_texte, taille_police_statut), 
                text=f"Terminée - record : {temps // 60}min {temps % 60}s"
            )
    
    elif statut == "en_cours":

        textes["statut"] = \
            canvas.create_text(
                (x_textes, 
                 coord[1] + epaisseur_bordure_fiche + 3 * ecart_vertical + \
                    taille_police_nom + taille_police_type), 
                anchor=tk.NW, 
                fill=couleur_texte, 
                font=(style_police_texte, taille_police_statut), 
                text=f"Partie en cours - temps : {temps // 60}min {temps % 60}s"
            )
        
    taille_police_date: int = hauteur_fond // 13

    textes["date"] = \
        canvas.create_text(
            (x_textes, 
             coord[1] + epaisseur_bordure_fiche + 4 * ecart_vertical + \
                taille_police_nom + taille_police_type + taille_police_statut), 
            anchor=tk.NW, 
            fill=couleur_texte, 
            font=(style_police_texte, taille_police_date), 
            text=date
        )

    fiche: dict[str, list[int] | dict[str, int]] = \
        {"fond" : fond, "bordure" : bordure, "textes" : textes}

    y_boutons: int = y_fond + hauteur_fond // 5
    hauteur_boutons: int = 3 * hauteur_fond // 5
    ecart_horizontal: int = largeur_fond // 32
    largeur_boutons: int = 15 * largeur_fond // 64
    police_boutons: tuple[str, int] = (style_police_boutons, hauteur_boutons // 4)

    x_suppr: int = x_fond + largeur_fond - ecart_horizontal - largeur_boutons
    bouton_suppr: dict[str, list[int] | int] = \
        creer_bouton_rect(
            canvas=canvas, 
            coord=(x_suppr, y_boutons), 
            largeur=largeur_boutons, 
            hauteur=hauteur_boutons, 
            tag=tag, 
            texte="Suppr", 
            couleur_bordure=couleur_bordure, 
            couleur_fond=couleur_fond, 
            couleur_texte=couleur_texte, 
            epaisseur_bordure=epaisseur_bordure_boutons, 
            police=police_boutons
        )
    
    x_charger: int = x_suppr - ecart_horizontal - largeur_boutons
    bouton_charger: dict[str, list[int] | int] = \
        creer_bouton_rect(
            canvas=canvas, 
            coord=(x_charger, y_boutons), 
            largeur=largeur_boutons, 
            hauteur=hauteur_boutons, 
            tag=tag, 
            texte="Charger", 
            couleur_bordure=couleur_bordure, 
            couleur_fond=couleur_fond, 
            couleur_texte=couleur_texte, 
            epaisseur_bordure=epaisseur_bordure_boutons, 
            police=police_boutons
        )
    
    return  {"fiche" : fiche, "bouton_charger" : bouton_charger, "bouton_suppr" : bouton_suppr}


def creer_fiche_puzzle(
        canvas: tk.Canvas,
        coord: tuple[int, int],
        largeur: int,
        hauteur: int,
        tag: str,
        image: list,
        couleur_fond: str,
        couleur_bordure: str, 
        couleur_texte: str, 
        epaisseur_bordure_fiche: int,
        epaisseur_bordure_boutons: int,
        style_police_boutons: str
    ) -> dict[str, dict[str, list[int] | dict[str, int]] | dict[str, list[int] | int]]:

    bordure: list[int] = creer_cadre(
        canvas=canvas,
        coord=coord,
        largeur=largeur,
        hauteur=hauteur,
        couleur=couleur_bordure,
        rayon_coins=epaisseur_bordure_fiche,
        tag=tag
    )

    x_fond: int = coord[0] + epaisseur_bordure_fiche
    y_fond: int = coord[1] + epaisseur_bordure_fiche
    largeur_fond: int = largeur - 2 * epaisseur_bordure_fiche
    hauteur_fond: int = hauteur - 2 * epaisseur_bordure_fiche
    fond: int = canvas.create_rectangle(
        ((x_fond, y_fond), (x_fond + largeur_fond, y_fond + hauteur_fond)), 
        fill=couleur_fond, 
        tags=tag, 
        outline=couleur_fond
    )

    # aperçu dessiné : les cases déjà remplies forment le motif de la grille
    n = len(image)
    cote = 100 / n
    x_ap, y_ap = x_fond + largeur_fond // 6 + 7 - 50, y_fond + hauteur_fond // 2 - 50
    apercu = [canvas.create_rectangle(x_ap + c * cote, y_ap + l * cote, x_ap + (c + 1) * cote, y_ap + (l + 1) * cote,
                                      fill="#5C8DBD" if image[l][c] else "#eeeeee", outline="#999999", tags=tag)
              for l in range(n) for c in range(n)]
    fiche: dict[str, list[int] | dict[str, int]] = \
        {"fond": fond, "bordure": bordure, "image" : apercu}
    
    y_boutons: int = y_fond + hauteur_fond // 5
    hauteur_boutons: int = 3 * hauteur_fond // 5
    ecart_horizontal: int = largeur_fond // 16
    largeur_boutons: int = largeur_fond // 2
    police_boutons: tuple[str, int] = (style_police_boutons, hauteur_boutons // 4)
    x_charger: int = x_fond + largeur_fond - ecart_horizontal - largeur_boutons
    bouton_charger: dict[str, list[int] | int] = \
        creer_bouton_rect(
            canvas=canvas,
            coord=(x_charger, y_boutons),
            largeur=largeur_boutons,
            hauteur=hauteur_boutons,
            tag=tag,
            texte="Charger",
            couleur_bordure=couleur_bordure,
            couleur_fond=couleur_fond,
            couleur_texte=couleur_texte,
            epaisseur_bordure=epaisseur_bordure_boutons,
            police=police_boutons
        )

    return {"fiche": fiche, "bouton_charger": bouton_charger}


def renvoyer_mode_et_dif(
        canvas: tk.Canvas, 
        boutons_mode: list[dict[str, int | list[int]]], 
        boutons_dif: list[dict[str, int | list[int]]],
        couleurs_bouton_act: dict[str, str], 
    ) -> dict[str, str | int | None]:

    mode: str = None
    for bouton in boutons_mode:
        if canvas.itemcget(
            tagOrId=bouton["fond"], 
            option="fill"
        ) == couleurs_bouton_act["couleur_fond"]:
            mode: str = canvas.itemcget(
                tagOrId=bouton["texte"], 
                option="text"
            ).lower().strip()

    difficulte: int = None
    for bouton in boutons_dif:
        if canvas.itemcget(
            tagOrId=bouton["fond"], 
            option="fill"
        ) == couleurs_bouton_act["couleur_fond"]:
            texte: str = canvas.itemcget(
                tagOrId=bouton["texte"], 
                option="text"
            ).lower().strip()
            if texte == "très difficile":
                difficulte: int = 4
            elif texte == "difficile":
                difficulte: int = 3
            elif texte == "moyen":
                difficulte: int = 2
            elif texte == "facile":
                difficulte: int = 1
    
    return {"mode" : mode, "difficulte" : difficulte}


def creer_grille_sudoku_irregulier(
    canvas: tk.Canvas, 
    tag: str, 
    coord: tuple[int, int], 
    nb_case_cote: int, 
    longueur_cote_case: int, 
    plan_cage: list[list[int]]
) -> dict[str, list[dict[str, int]] | list[int]]:
    """
    Permet de dessiner une grille de sudoku irregulier.
    """
    # Son format : [ {"case_vide": 1, "texte": 2} ...] où 1 et 2 sont les identifiants de la case vide et le texte
    cases: list[dict[str, int]] = []
    
    # Quadrilage de base à l'aide de deux boucles
    for rangee in range(nb_case_cote):
        for colonne in range(nb_case_cote):
            # On calcule la position exacte pour chaque case
            x_case: int = coord[0] + colonne * longueur_cote_case
            y_case: int = coord[1] + rangee * longueur_cote_case
            
            # On crée cette case
            nouvelle_case = creer_case(
                canvas=canvas, 
                tag=tag, 
                coord=(x_case, y_case), 
                longueur_cote=longueur_cote_case
            )
            cases.append(nouvelle_case) 
    
    # Création du pourtour
    bordures: list[int] = [] 
    longueur_totale: int = nb_case_cote * longueur_cote_case
    
    cadre_exterieur = creer_cadre(
        canvas=canvas, 
        coord=coord, 
        largeur=longueur_totale, 
        hauteur=longueur_totale, 
        couleur="#000000", 
        rayon_coins=0,
        tag=tag
    )
    bordures.extend(cadre_exterieur) 

    # Delimitation des bordures des cages
    EPAISSEUR_BORDURE: int = 3 
    
    for i in range(nb_case_cote):
        for j in range(nb_case_cote):
            # On détermine les coordonnées des 4 coins de notre case traitée
            x1: int = coord[0] + j * longueur_cote_case
            y1: int = coord[1] + i * longueur_cote_case
            x2: int = x1 + longueur_cote_case
            y2: int = y1 + longueur_cote_case
            

            num_cage: int = plan_cage[i][j]
            
            # On détermine si notre case actuelle est limitrophe à droite d'une autre cage
            # Ce qui revient à voir si la case à droite de celle qu'on traite est differente et evidemment qj'on ne soit pas dans la derniere colonne
            if j < nb_case_cote - 1 and plan_cage[i][j+1] != num_cage:
                bordures.append(
                    canvas.create_line(x2, y1, x2, y2, fill="#000000", width=EPAISSEUR_BORDURE, tags=tag)
                )
                
            # De meme on regarde si notre case est limitrophe en bas
            # Ce qui revient à voir si la case en bas de celle qu'on traite est differente et qu'evidemment qu'on ne soit pas dans la derniere ligne
            if i < nb_case_cote - 1 and plan_cage[i+1][j] != num_cage:
                bordures.append(
                    canvas.create_line(x1, y2, x2, y2, fill="#000000", width=EPAISSEUR_BORDURE, tags=tag)
                )

    # Maintenant faisons que les cases soient interactives
    sequence: str = "<Button-1>"
    FUNC = entree_focus_case
    for case in cases:
        case_vide: int = case["case_vide"]
        texte: int = case["texte"]
        canvas.tag_bind(
            tagOrId=case_vide, 
            sequence=sequence, 
            func=lambda event, case=case: FUNC(
                canvas=canvas, 
                case=case, 
                valeur_max=nb_case_cote, 
                cases=cases
            )
        )
        canvas.tag_bind(
            tagOrId=texte, 
            sequence=sequence, 
            func=lambda event, case=case: FUNC(
                canvas=canvas, 
                case=case, 
                valeur_max=nb_case_cote, 
                cases=cases
            )
        )
        
    return {"cases": cases, "bordures": bordures}


def ajouter_indications_kenken(canvas: tk.Canvas, dico_cage: dict, x_grille: int, y_grille: int, longueur_cote_case: int, tag: str):
    """ Ajoute les indications des cibles et des opérations pour le Kenken"""
    
    for nom_cage in dico_cage:
        # On accède directement aux données avec les clés
        infos_cage = dico_cage[nom_cage]
        cible  = infos_cage["cible"]
        operation = infos_cage["operation"]

        texte_indication = str(cible) + str(operation)

        liste_cases = infos_cage["cases"]

        # On doit trouver la case la plus haute et la plus à gauche parmi ces cases
        case_haut_gauche = liste_cases[0] 

        for case in liste_cases:
        # Si la ligne est plus haute, ou si ligne est à la meme hauteur mais plus à gauche
            if case[0] < case_haut_gauche[0] or (case[0] == case_haut_gauche[0] and case[1] < case_haut_gauche[1]):
                case_haut_gauche = case

        lig, col = case_haut_gauche

        # Calcul des coordonnées 
        x_texte = x_grille + (col * longueur_cote_case) + 4
        y_texte = y_grille + (lig * longueur_cote_case) + 4

        canvas.create_text(
            x_texte, 
            y_texte,
            text=texte_indication,
            anchor="nw",
            font=("Arial", 10, "bold"),
            fill="black",
            tags=(tag, "indication_kenken")
        )


def creer_trait_consecutif(canvas, x1, y1, x2, y2, epaisseur=7, marge=5):
    if x1 == x2:  # Vertical
        canvas.create_line(x1, y1 + marge, x2, y2 - marge, width=epaisseur, capstyle=tk.ROUND)
    elif y1 == y2:  # Horizontal
        canvas.create_line(x1 + marge, y1, x2 - marge, y2, width=epaisseur, capstyle=tk.ROUND)


def creer_grille_sudoku_consecutif(
    canvas: tk.Canvas, 
    tag: str, 
    coord: tuple[int, int], 
    nb_case_cote: int, 
    longueur_cote_case: int, 
    liste_doublons: list[tuple[tuple[int, int], tuple[int, int]]],
) -> dict[str, list[dict[str, int]] | list[int]]:
    """
    Permet de dessiner une grille de sudoku consecutif.
    """
    # Son format : [ {"case_vide": 1, "texte": 2} ...] où 1 et 2 sont les identifiants de la case vide et le texte
    cases: list[dict[str, int]] = []
    
    # Quadrilage de base à l'aide de deux boucles
    for rangee in range(nb_case_cote):
        for colonne in range(nb_case_cote):
            # On calcule la position exacte pour chaque case
            x_case: int = coord[0] + colonne * longueur_cote_case
            y_case: int = coord[1] + rangee * longueur_cote_case
            
            # On crée cette case
            nouvelle_case = creer_case(
                canvas=canvas, 
                tag=tag, 
                coord=(x_case, y_case), 
                longueur_cote=longueur_cote_case
            )
            cases.append(nouvelle_case) 
    
    for i in liste_doublons:
        case1, case2 = i
        x1 = coord[0] + case1[1] * longueur_cote_case
        y1 = coord[1] + case1[0] * longueur_cote_case
        x2 = coord[0] + case2[1] * longueur_cote_case
        y2 = coord[1] + case2[0] * longueur_cote_case
        
        creer_trait_consecutif(canvas, x1, y1, x2, y2)


    # Création du pourtour
    bordures: list[int] = [] 
    longueur_totale: int = nb_case_cote * longueur_cote_case
    
    cadre_exterieur = creer_cadre(
        canvas=canvas, 
        coord=coord, 
        largeur=longueur_totale, 
        hauteur=longueur_totale, 
        couleur="#000000", 
        rayon_coins=0,
        tag=tag
    )
    bordures.extend(cadre_exterieur) 

    # Delimitation des bordures des cages
    EPAISSEUR_BORDURE: int = 3 
    
    for i in range(nb_case_cote):
        for j in range(nb_case_cote):
            # On détermine les coordonnées des 4 coins de notre case traitée
            x1: int = coord[0] + j * longueur_cote_case
            y1: int = coord[1] + i * longueur_cote_case
            x2: int = x1 + longueur_cote_case
            y2: int = y1 + longueur_cote_case
            

           

    # Maintenant faisons que les cases soient interactives
    sequence: str = "<Button-1>"
    FUNC = entree_focus_case
    for case in cases:
        case_vide: int = case["case_vide"]
        texte: int = case["texte"]
        canvas.tag_bind(
            tagOrId=case_vide, 
            sequence=sequence, 
            func=lambda event, case=case: FUNC(
                canvas=canvas, 
                case=case, 
                valeur_max=nb_case_cote, 
                cases=cases
            )
        )
        canvas.tag_bind(
            tagOrId=texte, 
            sequence=sequence, 
            func=lambda event, case=case: FUNC(
                canvas=canvas, 
                case=case, 
                valeur_max=nb_case_cote, 
                cases=cases
            )
        )
        
    return {"cases": cases, "bordures": bordures}

def sauvegarder_auto_puzzle(
        canvas: tk.Canvas,
        cases: list[dict[str, int]],
        type_grille: str,
        nom_puzzle: str
    ) -> None:
    import json
    grille = renvoyer_grille(canvas=canvas, cases=cases)
    with open('Puzzles/Groupe_de_puzzles.json', 'r') as f:
        data = json.load(f)
    data[type_grille][nom_puzzle + "_progression"] = grille  
    with open('Puzzles/Groupe_de_puzzles.json', 'w') as f:
        json.dump(data, f, indent=4)

def reset_puzzle(
        canvas: tk.Canvas,
        cases: list[dict[str, int]],
        type_grille: str,
        nom_puzzle: str
    ) -> None:
    import json

    with open('Puzzles/Groupe_de_puzzles.json', 'r') as f:
        data = json.load(f)
    
    cle_progression = nom_puzzle + "_progression"
    if cle_progression in data[type_grille]:
        del data[type_grille][cle_progression]
        with open('Puzzles/Groupe_de_puzzles.json', 'w') as f:
            json.dump(data, f, indent=4)

    for case in cases:
        case_vide = case["case_vide"]
        couleur = canvas.itemcget(tagOrId=case_vide, option="fill")
        if couleur not in [COULEUR_CASE_VERR, COULEUR_CASE_PROBLEME_VERR]:
            canvas.itemconfig(tagOrId=case["texte"], text="")
            canvas.itemconfig(tagOrId=case_vide, fill=COULEUR_CASE)

    list_coord = verification_cases_sudoku(canvas=canvas, cases=cases)[0]
    afficher_conflits(canvas=canvas, list_coord=list_coord, cases=cases)

def reset_focus_cases_bordel_de_louis(
    canvas: tk.Canvas, 
    cases: list[dict[str, int]], 
    couleur_nombres_normale: str, 
    couleur_bordure_cases_normale: str,
    func_afficher_conflits=None,
) -> None:

    canvas.unbind_all(sequence="<KeyPress>")
    canvas.delete("clavier_num")
    changer_couleur_nombres(canvas=canvas, cases=cases, couleur=couleur_nombres_normale)
    for case in cases:
        case_vide: int = case["case_vide"]
        canvas.itemconfig(tagOrId=case_vide, width=1, outline=couleur_bordure_cases_normale)
        canvas.tag_lower(case_vide)

    if func_afficher_conflits is not None:
        func_afficher_conflits()
    else:
        list_coord = verification_cases_sudoku(canvas=canvas, cases=cases)
        afficher_conflits(canvas=canvas, list_coord=list_coord, cases=cases)


def entree_focus_case_bordel_de_louis(
        canvas: tk.Canvas, 
        case: dict[str, int], 
        valeur_max: int, 
        cases: list[dict[str, int]], 
        couleur_nombres_normale: str, 
        couleur_bordure_cases_normale: str,
        func_afficher_conflits=None,
    ) -> None:
    
    case_vide: int = case["case_vide"]
    texte: int = case["texte"]

    reset_focus_cases(
        canvas=canvas, 
        cases=cases, 
        couleur_nombres_normale=couleur_nombres_normale, 
        couleur_bordure_cases_normale=couleur_bordure_cases_normale,
        func_afficher_conflits=func_afficher_conflits,
    )

    COULEUR_INDICATION: str = "#3185ED"

    canvas.tag_raise(case_vide)
    canvas.tag_raise(texte)
    canvas.itemconfig(
        tagOrId=case_vide, 
        width=4, 
        outline=COULEUR_INDICATION
    )

    LARGEUR_CLAVIER_NUM: int = 250
    HAUTEUR_CLAVIER_NUM: int = 400
    creer_clavier_numerique(
        canvas=canvas, 
        coord=(LARGEUR_PIXEL_FENETRE - 300, 150), 
        largeur=LARGEUR_CLAVIER_NUM, 
        hauteur=HAUTEUR_CLAVIER_NUM, 
        case=case, 
        valeur_max=valeur_max, 
        cases=cases, 
        couleur_nombres_normale=couleur_nombres_normale, 
        couleur_nombres_indication=COULEUR_INDICATION
    )
    
    canvas.bind_all(
        sequence="<KeyPress>", 
        func=lambda event: modifier_valeur_case_grille(
            event, 
            canvas=canvas, 
            case=case,
            valeur_max=valeur_max, 
            cases=cases, 
            couleur_nombres_normale=couleur_nombres_normale, 
            couleur_nombres_indication=COULEUR_INDICATION, 
            couleur_bordure_cases_normale=couleur_bordure_cases_normale
        )
    )
    
def afficher_chrono(
        canvas: tk.Canvas,
        temps_depart: int,
        tag: str,
) -> callable:
    texte_chrono: int = canvas.create_text(
        (LARGEUR_PIXEL_FENETRE // 2, 30),
        text="",
        font=("Century", 20),
        fill="#000000",
        tags=tag,
    )
    
    temps_actuel: list[int] = [temps_depart] 

    def mettre_a_jour(temps: int) -> None:
        if canvas.find_withtag(texte_chrono):
            temps_actuel[0] = temps
            minutes: int = temps // 60
            secondes: int = temps % 60
            canvas.itemconfig(
                tagOrId=texte_chrono,
                text=f"{minutes:02d}:{secondes:02d}",
            )
            canvas.after(1000, mettre_a_jour, temps + 1)

    mettre_a_jour(temps_depart)
    
    return lambda: temps_actuel[0]  