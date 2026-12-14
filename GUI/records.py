import tkinter as tk

from GUI.fenetre import LARGEUR_PIXEL_FENETRE, HAUTEUR_PIXEL_FENETRE
from GUI.widgets import creer_boutton_arrondi, survole_non_survole
from GUI.animations import retour_menu
from GUI.decorations import creer_cadre
from Grille.historique import charger, MODES, SUCCES, CATEGORIES
from Grille.elo import elo, niveau, txt
from GUI.boutons import Pastille
from GUI.succes import aller_succes
from GUI.graphes import graphe_elo, graphe_progres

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
    # meilleurs temps : une ligne par mode, une colonne par difficulté
    titre(60, "Meilleurs temps")
    colonnes = {1: (205, "Facile"), 2: (260, "Moyen"), 3: (318, "Diff."), 4: (378, "T. diff.")}
    for x, nom in colonnes.values():
        canvas.create_text(x, 178, text=nom, fill="#BBBBBB", font=(POLICE, 11, "bold"), tags=TAG)
    for i, mode in enumerate(MODES):
        y = 205 + 31 * i
        canvas.create_text(58, y, text=mode.capitalize(), fill=BLANC, font=(POLICE, 14), anchor=tk.W, tags=TAG)
        for dif, (x, _) in colonnes.items():
            temps = [p["temps"] for p in h["parties"] if p["mode"] == mode and p["dif"] == dif]
            canvas.create_text(x, y, text=temps_txt(min(temps)) if temps else "-",
                               fill=BLANC if temps else "#8a8a8a", font=(POLICE, 12), tags=TAG)
    # succès : avancement par catégorie, détail sur une page déroulante
    titre(460, f"Succès ({sum(k in h['succes'] for k in SUCCES)}/{len(SUCCES)})")
    for i, cat in enumerate(CATEGORIES):
        cles = [k for k, v in SUCCES.items() if v[0] == cat]
        fait, y = sum(k in h["succes"] for k in cles), 180 + 37 * i
        canvas.create_text(460, y, text=cat, fill=BLANC, font=(POLICE, 14), anchor=tk.W, tags=TAG)
        canvas.create_text(820, y, text=f"{fait}/{len(cles)}", fill=BLANC, font=(POLICE, 13), anchor=tk.E, tags=TAG)
        canvas.create_rectangle(460, y + 13, 820, y + 19, fill="#2b2b2b", outline="", tags=TAG)
        if fait:
            canvas.create_rectangle(460, y + 13, 460 + 360 * fait // len(cles), y + 19, fill="#F1C40F",
                                    outline="", tags=TAG)

    def voir():
        canvas.delete(TAG, "bouton_records_retour")
        aller_succes(canvas, lambda: aller_records(canvas))
    Pastille(canvas, (640, 468), 280, 46, "Voir tous les succès", voir, style="bleu",
             police=("Century", 14, "bold"), tags=(TAG,))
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
    pct, rang, teinte = niveau()
    canvas.create_text(40, 532, text=f"{rang} · {pct:.1f} %".replace(".", ","), anchor=tk.W, fill=teinte,
                       font=(POLICE, 17, "bold"), tags=(TAG, "lien_progres"))
    canvas.create_rectangle(250, 524, 1090, 540, fill="#2b2b2b", outline="", tags=(TAG, "lien_progres"))
    if pct:
        canvas.create_rectangle(250, 524, 250 + 840 * pct / 100, 540, fill=teinte, outline="",
                                tags=(TAG, "lien_progres"))
    canvas.create_text(1240, 532, text=f"Elo {txt(elo())}", anchor=tk.E, fill=BLANC, font=(POLICE, 17, "bold"),
                       tags=(TAG, "lien_elo"))
    for lien, ouvrir in (("lien_elo", graphe_elo), ("lien_progres", graphe_progres)):
        canvas.tag_bind(lien, "<Button-1>", lambda e, f=ouvrir: f(canvas))
        canvas.tag_bind(lien, "<Enter>", lambda e: canvas.config(cursor="hand2"))
        canvas.tag_bind(lien, "<Leave>", lambda e: canvas.config(cursor=""))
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
