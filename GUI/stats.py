import tkinter as tk

from GUI.fenetre import LARGEUR_PIXEL_FENETRE, HAUTEUR_PIXEL_FENETRE
from GUI.widgets import creer_boutton_arrondi, survole_non_survole
from GUI.animations import mouvement_exterieur_fond_menu, retour_menu
from Grille.sauvegarde import charger_stats
from GUI.decorations import creer_cadre
from GUI.records import aller_records
from GUI.boutons import Pastille
from GUI import profils


def aller_stats(canvas: tk.Canvas, animer: bool = True) -> None:
    """
    Affiche la page des statistiques
    """
    if animer:
        mouvement_exterieur_fond_menu(canvas=canvas)

    TAG: str = "stats"

    # fond
    COULEUR_FOND: str = "#373737"

    canvas.create_rectangle(
        ((0, 0), (LARGEUR_PIXEL_FENETRE, HAUTEUR_PIXEL_FENETRE)), 
        fill=COULEUR_FOND, 
        outline=COULEUR_FOND, 
        tags=TAG
    )
    
    # texte / titre
    COULEUR_TEXT: str = "#ffffff"
    POLICE: str = "Bell MT"

    canvas.create_text(
        (LARGEUR_PIXEL_FENETRE // 2, 50), 
        anchor=tk.CENTER, 
        text="Statistiques", 
        fill=COULEUR_TEXT, 
        font=(POLICE, 60), 
        tags=TAG
    )
    
    # cadre
    COULEUR_CADRE: str = "#444444"
    ECART_CENTRE: int = 250
    XY: tuple[int, int] = (LARGEUR_PIXEL_FENETRE // 2 - ECART_CENTRE, 110)
    LARGEUR_CADRE: int = 2 * ECART_CENTRE
    HAUTEUR_CADRE: int = 390
    RAYON_COINS: int = 20

    creer_cadre(
        canvas=canvas, 
        coord=XY, 
        largeur=LARGEUR_CADRE, 
        hauteur=HAUTEUR_CADRE, 
        couleur=COULEUR_CADRE, 
        rayon_coins=RAYON_COINS, 
        tag=TAG
    )

    # texte / stats
    PARAMS_TEXT: dict[str, str | tuple[str, int]] = {
        "anchor" : tk.W, 
        "fill" : COULEUR_TEXT, 
        "font" : (POLICE, 15), 
        "tags" : TAG
    }

    X_TEXT: int = XY[0] + 20

    canvas.create_text(
        (X_TEXT, 140), 
        text="Parties terminées : ", 
        **PARAMS_TEXT
    )

    canvas.create_text(
        (X_TEXT, 170), 
        text="Parties niveau facile terminées : ", 
        **PARAMS_TEXT
    )

    canvas.create_text(
        (X_TEXT, 200), 
        text="Parties niveau moyen terminées : ", 
        **PARAMS_TEXT
    )

    canvas.create_text(
        (X_TEXT, 230), 
        text="Parties niveau difficile terminées : ", 
        **PARAMS_TEXT
    )

    canvas.create_text(
        (X_TEXT, 260), 
        text="Erreurs commises : ", 
        **PARAMS_TEXT
    )

    canvas.create_text(
        (X_TEXT, 290), 
        text="Moyenne erreurs commises par partie : ", 
        **PARAMS_TEXT
    )

    canvas.create_text(
        (X_TEXT, 320), 
        text="Aides utilisées : ", 
        **PARAMS_TEXT
    )

    canvas.create_text(
        (X_TEXT, 350), 
        text="Moyenne aides utilisées par partie : ", 
        **PARAMS_TEXT
    )

    canvas.create_text(
        (X_TEXT, 380), 
        text="Puzzles terminés : ", 
        **PARAMS_TEXT
    )

    canvas.create_text((X_TEXT, 410), text="Temps de jeu total : ", **PARAMS_TEXT)
    canvas.create_text((X_TEXT, 440), text="Durée moyenne d'une partie : ", **PARAMS_TEXT)
    s = charger_stats()
    duree = lambda t: f"{t // 3600} h {t % 3600 // 60:02d} min {t % 60:02d} s"
    parties = max(s["termine"], 1)
    valeurs = [s["termine"], s["facile"], s["moyen"], f'{s["difficile"]} (très difficile : {s["tres_difficile"]})',
               s["erreur"], f'{s["erreur"] / parties:.1f}', s["aide"], f'{s["aide"] / parties:.1f}', s["puzzle"],
               duree(s["temps_total"]), duree(s["temps_termine"] // max(s["chronometrees"], 1))]
    for i, valeur in enumerate(valeurs):
        canvas.create_text((XY[0] + LARGEUR_CADRE - 20, 140 + 30 * i), text=valeur, anchor=tk.E,
                           fill=COULEUR_TEXT, font=(POLICE, 15), tags=TAG)

    # bouton de retour au menu
    LARGEUR_BOUTON: int = 300
    HAUTEUR_BOUTON: int = 124
    X_BOUTON: int = (LARGEUR_PIXEL_FENETRE - LARGEUR_BOUTON) // 2
    Y_BOUTON: int = HAUTEUR_PIXEL_FENETRE - HAUTEUR_BOUTON - 50

    COULEURS_BOUTON: dict[str, str] = {
        "couleur_fond" : "#939393",
        "couleur_bordure" : "#ADADAD", 
        "couleur_fond_surv" : "#636363",
        "couleur_bordure_surv" : "#454545"
    }

    TAG_REC: str = "bouton_stats_records"
    rec = creer_boutton_arrondi(canvas=canvas, coord=(60, Y_BOUTON), tag=TAG_REC, texte="Records et succès",
                                largeur=300, hauteur=HAUTEUR_BOUTON, police=("Cooper Black", 16),
                                epaisseur_bordure=2, couleur_texte="#ffffff",
                                couleur_fond=COULEURS_BOUTON["couleur_fond"],
                                couleur_bordure=COULEURS_BOUTON["couleur_bordure"])
    survole_non_survole(canvas=canvas, tags_ou_ids=[TAG_REC], fond=rec["fond"], bordure=rec["bordure"],
                        couleurs=COULEURS_BOUTON)
    TAG_RETOUR: str = "bouton_stats_retour"
    canvas.tag_bind(TAG_REC, "<Button-1>",
                    lambda event: (canvas.delete(TAG, TAG_RETOUR, TAG_REC), aller_records(canvas)))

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
            couleur_fond=COULEURS_BOUTON["couleur_fond"], 
            couleur_bordure=COULEURS_BOUTON["couleur_bordure"]
        )
    
    survole_non_survole(
        canvas=canvas, 
        tags_ou_ids=[TAG_RETOUR], 
        fond=bouton_retour["fond"], 
        bordure=bouton_retour["bordure"], 
        couleurs=COULEURS_BOUTON
    )
    
    canvas.tag_bind(
        tagOrId=TAG_RETOUR, 
        sequence="<Button-1>", 
        func=lambda event: retour_menu(
            canvas=canvas, 
            tags_ou_ids=[TAG, TAG_RETOUR, TAG_REC]
        )
    )

    # profils joueurs
    entree_nom = []

    def rafraichir():
        for e in entree_nom:
            e.destroy()
        canvas.delete(TAG, TAG_RETOUR, TAG_REC)
        aller_stats(canvas, animer=False)

    def suivant():
        noms = profils.lister()
        profils.appliquer(noms[(noms.index(profils.actuel()) + 1) % len(noms)])
        rafraichir()

    def nouveau():
        canvas.delete(bouton_nouveau.tag)
        e = tk.Entry(canvas, width=12, font=("Century", 13), justify="center", relief="flat", highlightthickness=3,
                     highlightbackground="#939393", highlightcolor="#5C8DBD")
        entree_nom.append(e)
        canvas.create_window(1010, 640, window=e, tags=TAG)
        e.focus_set()

        def valider():
            if profils.creer(e.get()):
                rafraichir()
            else:
                e.config(highlightbackground="#E05555", highlightcolor="#E05555")
        e.bind("<Return>", lambda ev: valider())
        Pastille(canvas, (1160, 640), 110, 44, "Créer", valider, style="bleu", police=("Century", 13, "bold"),
                 info="Lettres, chiffres, espace (16 max)", tags=(TAG,))

    Pastille(canvas, (1080, 575), 300, 48, f"Profil : {profils.actuel()}", suivant, style="gris",
             police=("Century", 14, "bold"), info="Changer de profil", tags=(TAG,))
    bouton_nouveau = Pastille(canvas, (1080, 640), 300, 48, "+ Nouveau profil", nouveau, style="gris",
                              police=("Century", 14, "bold"), tags=(TAG,))
