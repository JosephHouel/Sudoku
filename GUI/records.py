import tkinter as tk

from GUI.fenetre import LARGEUR_PIXEL_FENETRE, HAUTEUR_PIXEL_FENETRE
from GUI.widgets import creer_boutton_arrondi, survole_non_survole
from GUI.animations import retour_menu
from GUI.decorations import creer_cadre
from Grille.historique import charger, MODES, SUCCES

DIFFICULTES = {1: "facile", 2: "moyen", 3: "difficile", 4: "très difficile"}


def temps_txt(t):
    return f"{t // 60:02d}:{t % 60:02d}"


def aller_records(canvas: tk.Canvas) -> None:
    """Page des meilleurs temps, des succès et de la courbe des dernières parties."""
    TAG, BLANC, POLICE = "records", "#ffffff", "Bell MT"
    canvas.create_rectangle((0, 0, LARGEUR_PIXEL_FENETRE, HAUTEUR_PIXEL_FENETRE), fill="#373737",
                            outline="#373737", tags=TAG)
    canvas.create_text(LARGEUR_PIXEL_FENETRE // 2, 50, text="Records et succès", fill=BLANC,
                       font=(POLICE, 50), tags=TAG)
    h = charger()
    for x, largeur in ((40, 380), (440, 400), (860, 380)):
        creer_cadre(canvas=canvas, coord=(x, 110), largeur=largeur, hauteur=400, couleur="#444444",
                    rayon_coins=20, tag=TAG)
    titre = lambda x, texte: canvas.create_text(x, 140, text=texte, fill=BLANC, font=(POLICE, 20, "bold"),
                                                anchor=tk.W, tags=TAG)
    # meilleurs temps par mode
    titre(60, "Meilleurs temps")
    for i, mode in enumerate(MODES):
        pris = [p for p in h["parties"] if p["mode"] == mode]
        meilleur = min(pris, key=lambda p: p["temps"]) if pris else None
        canvas.create_text(60, 190 + 45 * i, text=mode.capitalize(), fill=BLANC, font=(POLICE, 15),
                           anchor=tk.W, tags=TAG)
        canvas.create_text(400, 190 + 45 * i, anchor=tk.E, fill=BLANC if meilleur else "#8a8a8a",
                           font=(POLICE, 15), tags=TAG,
                           text=f"{temps_txt(meilleur['temps'])} ({DIFFICULTES.get(meilleur['dif'], '-')})"
                           if meilleur else "-")
    # succès
    titre(460, f"Succès ({len(h['succes'])}/{len(SUCCES)})")
    for i, (cle, (nom, desc)) in enumerate(SUCCES.items()):
        ok = cle in h["succes"]
        canvas.create_text(460, 188 + 31 * i, text=f"{'★' if ok else '☆'} {nom}", fill="#F1C40F" if ok else "#8a8a8a",
                           font=(POLICE, 14, "bold"), anchor=tk.W, tags=TAG)
        canvas.create_text(820, 188 + 31 * i, text=desc, fill=BLANC if ok else "#8a8a8a",
                           font=(POLICE, 10), anchor=tk.E, tags=TAG)
    # durée des dernières parties
    titre(880, "Dernières parties")
    dernieres = h["parties"][-15:]
    if dernieres:
        maxi = max(p["temps"] for p in dernieres) or 1
        largeur = 330 // 15
        canvas.create_text(1220, 140, text=f"max {temps_txt(maxi)}", fill="#BBBBBB", font=(POLICE, 11),
                           anchor=tk.E, tags=TAG)
        for i, p in enumerate(dernieres):
            x, hauteur = 885 + i * largeur, 270 * p["temps"] / maxi
            canvas.create_rectangle(x, 480 - hauteur, x + largeur - 4, 480, fill="#5C8DBD", outline="", tags=TAG)
    else:
        canvas.create_text(1050, 300, text="Aucune partie\nterminée pour l'instant", fill="#8a8a8a",
                           font=(POLICE, 14), justify=tk.CENTER, tags=TAG)
    # retour
    couleurs = {"couleur_fond": "#939393", "couleur_bordure": "#ADADAD",
                "couleur_fond_surv": "#636363", "couleur_bordure_surv": "#454545"}
    TAG_RETOUR = "bouton_records_retour"
    bouton = creer_boutton_arrondi(canvas=canvas, coord=((LARGEUR_PIXEL_FENETRE - 300) // 2, 560),
                                   tag=TAG_RETOUR, texte="Retour", largeur=300, hauteur=100,
                                   police=("Cooper Black", 16), epaisseur_bordure=2, couleur_texte="#ffffff",
                                   couleur_fond=couleurs["couleur_fond"], couleur_bordure=couleurs["couleur_bordure"])
    survole_non_survole(canvas=canvas, tags_ou_ids=[TAG_RETOUR], fond=bouton["fond"],
                        bordure=bouton["bordure"], couleurs=couleurs)
    canvas.tag_bind(TAG_RETOUR, "<Button-1>", lambda e: retour_menu(canvas=canvas, tags_ou_ids=[TAG, TAG_RETOUR]))
