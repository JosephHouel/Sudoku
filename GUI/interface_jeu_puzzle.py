from GUI.animations import supprimer_elements
from GUI.jeu import Jeu


def aller_grille_puzzle(canvas, type_grille, difficulte, temps_depart=0, nom_puzzle=None,
                        tags_ou_ids_page_suppr=None, widgets_page_suppr=None, grille_par_defaut=None,
                        grille_progression=None, indices_cases_verr=None) -> None:
    supprimer_elements(canvas=canvas, tags_ou_ids=tags_ou_ids_page_suppr, widgets=widgets_page_suppr)
    mode = "windoku" if "win" in nom_puzzle.lower() else "sudoku"
    Jeu(canvas, mode, difficulte, puzzle=nom_puzzle, depart=grille_par_defaut, progres=grille_progression)
