"""Classement Elo du joueur, jauge de niveau et leurs historiques."""
import json
import math
from Grille import historique

DEPART = 400  # comme un débutant sur Chess.com
FORCE = {1: 400, 2: 700, 3: 1000, 4: 1300}
PAR = {1: 420, 2: 660, 3: 960, 4: 1320}  # temps de référence en 9x9 (secondes)
GAIN = {1: 4, 2: 6, 3: 7, 4: 8}  # points de base d'une victoire
PERTE_MAX, GAIN_MAX = -20, 10
NIVEAUX = ((0, "Débutant", "#E05555"), (15, "Apprenti", "#E8893C"), (30, "Confirmé", "#F1C40F"),
           (50, "Expert", "#2ECC71"), (70, "Maître", "#4AA3FF"), (90, "Légende", "#C77DFF"))


def elo():
    return historique.charger().get("classement", DEPART)


def _ecrire(h):
    with open(historique.FICHIER, "w", encoding="utf-8") as f:
        json.dump(h, f)


def variation(avant, dif, temps, erreurs, aides, taille=9, gagne=True, avancement=0):
    """Points gagnés ou perdus sur une partie, toujours entre -20 et +10."""
    if not gagne:  # 3 vies ou chrono max raté : moins on a avancé, plus on perd
        perte = 18 - 14 * min(1, max(0, avancement)) + erreurs
        return -round(min(-PERTE_MAX, max(6, perte)))
    vitesse = min(1, max(0, 1.5 - temps / (PAR[dif] * (taille / 9) ** 2)))
    # une grille trop facile pour notre niveau rapporte beaucoup moins
    facteur = min(1, max(.1, 1 - (avant - FORCE[dif]) / 600))
    points = (GAIN[dif] + 2 * vitesse) * facteur - 3 * erreurs - 2 * aides
    return round(min(GAIN_MAX, max(PERTE_MAX, points)))


def maj_elo(dif, temps, erreurs, aides, taille=9, gagne=True, avancement=0):
    """Met à jour l'Elo et renvoie (nouvel Elo, variation)."""
    h, dif = historique.charger(), dif if dif in FORCE else 2
    avant = h.get("classement", DEPART)
    h["classement"] = max(100, avant + variation(avant, dif, temps, erreurs, aides, taille, gagne, avancement))
    h["elos"] = (h.get("elos", []) + [h["classement"]])[-200:]
    _ecrire(h)
    if not gagne:
        noter_progres()
    return h["classement"], h["classement"] - avant


def historique_elo():
    """Elo après chacune des 200 dernières parties classées."""
    h = historique.charger()
    return h.get("elos") or ([h["classement"]] if "classement" in h else [])


def rang(p):
    """(titre, couleur) correspondant à un pourcentage."""
    return [(t, c) for s, t, c in NIVEAUX if p >= s][-1]


def niveau():
    """Avancement global, lent et logarithmique : (pourcentage, titre, couleur).

    50 % viennent de l'Elo (la jauge peut donc régresser), 30 % de l'expérience
    accumulée et 20 % des succès.
    """
    h = historique.charger()
    e = min(1, max(0, (h.get("classement", DEPART) - DEPART) / 1400))
    xp = sum(x.get("dif") or 1 for x in historique.comptees(h["parties"]))
    succes = [1 if k in h["succes"] else min(1, v[5](historique.comptees(h["parties"], k)) / v[4])
              for k, v in historique.SUCCES.items()]
    p = (50 * math.log1p(3 * e) / math.log(4) + 30 * min(1, math.log1p(xp / 100) / math.log1p(50))
         + 20 * (sum(succes) / len(succes)) ** 2)  # au carré : les premiers succès pèsent peu
    p = round(p, 1)
    return (p, *rang(p))


def noter_progres():
    """Ajoute le niveau actuel à la courbe de progression."""
    p = niveau()[0]
    h = historique.charger()
    h["progres"] = h.get("progres", []) + [p]
    _ecrire(h)


def historique_progres():
    return historique.charger().get("progres") or []
