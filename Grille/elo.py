"""Classement Elo du joueur, jauge de niveau et leurs historiques."""
import json
import math
from Grille import historique

DEPART = 400  # comme un débutant sur Chess.com
BASE = {1: 8, 2: 9, 3: 10, 4: 10}  # gain maximum sans les bonus
BONUS_DEFI = 4  # victoire en 3 vies ou au chrono max
BONUS_ECLAIR = 1  # très difficile en moins de 4 minutes
LENTEUR = {1: 240, 2: 360, 3: 480, 4: 600}  # au-delà (en 9x9), -0,5 par minute entamée
ERREUR, AIDE, MALUS_ERREURS = 1.5, 1.5, 2  # le malus s'ajoute au-delà de 5 erreurs
DUEL = (6, 4, 2)  # 1er, 2e, 3e ; les autres : -1
PERTE_MAX = -20
NIVEAUX = ((0, "Débutant", "#E05555"), (15, "Apprenti", "#E8893C"), (30, "Confirmé", "#F1C40F"),
           (50, "Expert", "#2ECC71"), (70, "Maître", "#4AA3FF"), (90, "Légende", "#C77DFF"))


def elo():
    return historique.charger().get("classement", DEPART)


def _ecrire(h):
    with open(historique.FICHIER, "w", encoding="utf-8") as f:
        json.dump(h, f)


def txt(valeur, signe=False):
    """Elo lisible : 412,5 ou +8."""
    return format(valeur, "+g" if signe else "g").replace(".", ",")


def malus_erreurs(erreurs):
    return MALUS_ERREURS if erreurs > 5 else 0


def variation(dif, temps, erreurs, aides, taille=9, gagne=True, avancement=0, defi=False):
    """Points gagnés ou perdus sur une partie en solo."""
    if not gagne:  # 3 vies ou chrono max raté : moins on a avancé, plus on perd
        perte = 18 - 14 * min(1, max(0, avancement)) + erreurs + malus_erreurs(erreurs)
        return -round(min(-PERTE_MAX, max(6, perte)))
    points = BASE[dif] + (BONUS_DEFI if defi else 0) + (BONUS_ECLAIR if dif == 4 and temps < 240 else 0)
    retard = temps - LENTEUR[dif] * max(.5, (taille / 9) ** 2)
    points -= ERREUR * erreurs + AIDE * aides + malus_erreurs(erreurs) + max(0, math.ceil(retard / 60)) / 2
    return max(PERTE_MAX, points)


def _appliquer(points):
    h = historique.charger()
    avant = h.get("classement", DEPART)
    h["classement"] = max(100, avant + points)
    h["elos"] = (h.get("elos", []) + [h["classement"]])[-200:]
    _ecrire(h)
    return h["classement"], h["classement"] - avant


def maj_elo(dif, temps, erreurs, aides, taille=9, gagne=True, avancement=0, defi=False):
    """Met à jour l'Elo et renvoie (nouvel Elo, variation)."""
    resultat = _appliquer(variation(dif if dif in BASE else 2, temps, erreurs, aides, taille, gagne, avancement, defi))
    if not gagne:
        noter_progres()
    return resultat


def maj_elo_duel(rang_arrivee, erreurs):
    """Duel en ligne : points selon la place (0 = premier, None = pas terminé)."""
    points = DUEL[rang_arrivee] if rang_arrivee is not None and rang_arrivee < len(DUEL) else -1
    resultat = _appliquer(points - malus_erreurs(erreurs))
    noter_progres()
    return resultat


def historique_elo():
    """Elo après chacune des 200 dernières parties classées."""
    h = historique.charger()
    return h.get("elos") or ([h["classement"]] if "classement" in h else [])


def rang(p):
    """(titre, couleur) correspondant à un pourcentage."""
    return [(t, c) for s, t, c in NIVEAUX if p >= s][-1]


def pourcentage(elo_actuel, grilles):
    """Courbe un peu logarithmique : 99 % à 200 victoires (10 % à 15, 26 % à 40, 48 % à 80)."""
    # une victoire vaut à peu près 9 points d'Elo
    x = max(0, .8 * (elo_actuel - DEPART) / 9 + .2 * grilles)
    return round(min(100, 99 * math.log1p(x / 200) / math.log(2)), 1)


def niveau():
    """Niveau global : (pourcentage, titre, couleur).

    Il dépend surtout de l'Elo (il peut donc régresser) et un peu du nombre de grilles finies.
    """
    h = historique.charger()
    p = pourcentage(h.get("classement", DEPART), len(historique.comptees(h["parties"])))
    return (p, *rang(p))


def noter_progres():
    """Ajoute le niveau actuel à la courbe de progression."""
    p = niveau()[0]
    h = historique.charger()
    h["progres"] = h.get("progres", []) + [p]
    _ecrire(h)


def historique_progres():
    return historique.charger().get("progres") or []
