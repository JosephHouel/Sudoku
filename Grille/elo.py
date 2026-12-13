"""Classement Elo du joueur contre la force de la grille, et jauge de niveau."""
import json
from Grille import historique

DEPART = 400  # comme un débutant sur Chess.com
FORCE = {1: 400, 2: 700, 3: 1000, 4: 1300}
PAR = {1: 420, 2: 660, 3: 960, 4: 1320}  # temps de référence en 9x9 (secondes)
NIVEAUX = ((0, "Débutant", "#E05555"), (15, "Apprenti", "#E8893C"), (30, "Confirmé", "#F1C40F"),
           (50, "Expert", "#2ECC71"), (70, "Maître", "#4AA3FF"), (90, "Légende", "#C77DFF"))


def elo():
    return historique.charger().get("classement", DEPART)


def maj_elo(dif, temps, erreurs, aides, taille=9, gagne=True):
    """Met à jour l'Elo et renvoie (nouvel Elo, variation)."""
    h, dif = historique.charger(), dif if dif in FORCE else 2
    avant = h.get("classement", DEPART)
    score = 0
    if gagne:
        vitesse = min(1, max(0, 1.5 - temps / (PAR[dif] * (taille / 9) ** 2)))
        score = (vitesse + max(0, 1 - .15 * erreurs - .25 * aides)) / 2
    attendu = 1 / (1 + 10 ** ((FORCE[dif] - avant) / 400))
    h["classement"] = max(100, avant + round(40 * (score - attendu)))
    with open(historique.FICHIER, "w", encoding="utf-8") as f:
        json.dump(h, f)
    return h["classement"], h["classement"] - avant


def niveau():
    """Avancement moyen de tous les succès : (pourcentage, titre, couleur)."""
    h = historique.charger()
    parts = [1 if k in h["succes"] else min(1, v[5](h["parties"]) / v[4]) for k, v in historique.SUCCES.items()]
    p = int(100 * sum(parts) / len(parts))
    return (p, *[(t, c) for s, t, c in NIVEAUX if p >= s][-1])
