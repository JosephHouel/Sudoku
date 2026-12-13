from GUI.animations import supprimer_elements
from GUI.jeu import Jeu


def aller_grille(canvas, type_grille, difficulte, temps_depart=0, tags_ou_ids_page_suppr=None,
                 widgets_page_suppr=None, sauv=None, graine=None, defi=False, saisie=False) -> None:
    supprimer_elements(canvas=canvas, tags_ou_ids=tags_ou_ids_page_suppr, widgets=widgets_page_suppr)
    if type_grille == "hitori":
        from GUI.hitori import Hitori
        Hitori(canvas, {1: 5, 2: 6, 3: 7, 4: 8}.get(difficulte, 6), difficulte, sauv=sauv)
        return
    Jeu(canvas, type_grille, difficulte, sauv=sauv, graine=graine, defi=defi, saisie=saisie)
