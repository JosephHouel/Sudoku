"""Classement Elo du joueur, jauge de niveau et leurs historiques."""
import json
import math
from Grille import historique

DEPART = 400  # comme un débutant sur Chess.com
BASE = {1: 5, 2: 6, 3: 7, 4: 8}  # gain maximum sans les bonus (au niveau débutant)
BONUS_DEFI = 4  # victoire en 3 vies ou au chrono max
BONUS_ECLAIR = 1  # très difficile en moins de 40 % du temps de départ
# par jeu : temps visé au départ pour chaque difficulté (secondes), durée d'un palier de retard, points perdus par palier
TEMPS = {
    "sudoku": ((240, 360, 480, 600), 60, .5),
    "windoku": ((270, 390, 510, 660), 60, .5),
    "diagonal": ((270, 390, 510, 660), 60, .5),
    "consécutif": ((300, 420, 540, 720), 60, .5),
    "chaos": ((300, 420, 600, 780), 60, .5),
    "killer": ((420, 600, 780, 1020), 60, .4),
    "kakuro": ((420, 600, 840, 1080), 60, .4),  # plus long : un peu plus indulgent
    "kenken": ((90, 180, 240, 360), 30, .5),  # petites grilles (4x4 à 6x6)
    "16x16": ((900, 1200, 1500, 2100), 120, .5),
    "hitori": ((30, 45, 75, 105), 10, .5),  # très simple : très sévère
}
ERREUR, AIDE, MALUS_ERREURS = 1.5, 1.5, 2  # le malus s'ajoute au-delà de 5 erreurs
DUEL = (6, 4, 2)  # 1er, 2e, 3e ; les autres : -1
PERTE_MAX = -40
# Elo à partir duquel chaque difficulté devient le minimum
SEUILS = ((800, 4), (650, 3), (500, 2), (0, 1))
TAILLE_HITORI = {1: 5, 2: 6, 3: 7, 4: 8}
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


def ecart(elo_actuel):
    """Points au-dessus de l'Elo de départ."""
    return max(0, elo_actuel - DEPART)


def severite(elo_actuel):
    """Multiplicateur du malus de temps : 1 au départ, puis il grandit sans limite avec le niveau."""
    return 1 + ecart(elo_actuel) / 600


def temps_vise(mode, dif, elo_actuel):
    """Se resserre avec le niveau, sans jamais passer sous 35 % du temps de départ."""
    return TEMPS[mode][0][dif - 1] * (.35 + .65 * .5 ** (ecart(elo_actuel) / 800))


def difficulte_mini(elo_actuel=None):
    """Difficulté la plus basse proposée à ce niveau (1 à 4)."""
    e = elo() if elo_actuel is None else elo_actuel
    return next(dif for seuil, dif in SEUILS if e >= seuil)


def variation(dif, temps, erreurs, aides, mode="sudoku", gagne=True, avancement=0, defi=False, elo_actuel=DEPART):
    """Points gagnés ou perdus sur une partie en solo."""
    if not gagne:  # 3 vies ou chrono max raté : moins on a avancé, plus on perd
        perte = 18 - 14 * min(1, max(0, avancement)) + erreurs + malus_erreurs(erreurs)
        return -round(min(-PERTE_MAX, max(6, perte) * severite(elo_actuel)), 1)
    cibles, palier, cout = TEMPS[mode]
    # le gain de base fond avec le niveau (jamais sous 1), les bonus s'ajoutent ensuite
    points = max(1, BASE[dif] * .5 ** (ecart(elo_actuel) / 600))
    points += (BONUS_DEFI if defi else 0) + (BONUS_ECLAIR if dif == 4 and temps < .4 * cibles[3] else 0)
    paliers = math.ceil(max(0, temps - temps_vise(mode, dif, elo_actuel)) / palier)
    points -= ERREUR * erreurs + AIDE * aides + malus_erreurs(erreurs) + paliers * cout * severite(elo_actuel)
    if dif < difficulte_mini(elo_actuel):  # grille trop facile pour ce niveau : aucun gain
        points = min(0, points)
    return round(max(PERTE_MAX, points), 1)


def _appliquer(points, gain_duel=False):
    h = historique.charger()
    avant = h.get("classement", DEPART)
    if points > 0 and gain_duel:
        points = max(1, points * .5 ** (ecart(avant) / 600))
    h["classement"] = round(max(100, avant + points), 1)
    h["elos"] = (h.get("elos", []) + [h["classement"]])[-200:]
    _ecrire(h)
    return h["classement"], h["classement"] - avant


def maj_elo(dif, temps, erreurs, aides, mode, gagne=True, avancement=0, defi=False):
    """Met à jour l'Elo et renvoie (nouvel Elo, variation)."""
    resultat = _appliquer(variation(dif if dif in BASE else 2, temps, erreurs, aides, mode, gagne, avancement, defi, elo()))
    if not gagne:
        noter_progres()
    return resultat


def maj_elo_duel(rang_arrivee, erreurs):
    """Duel en ligne : points selon la place (0 = premier, None = pas terminé)."""
    points = DUEL[rang_arrivee] if rang_arrivee is not None and rang_arrivee < len(DUEL) else -1
    resultat = _appliquer(points - malus_erreurs(erreurs), gain_duel=True)
    noter_progres()
    return resultat


def historique_elo():
    """Elo après chacune des 200 dernières parties classées."""
    h = historique.charger()
    return h.get("elos") or ([h["classement"]] if "classement" in h else [])


def rang(p):
    """(titre, couleur) correspondant à un pourcentage."""
    return [(t, c) for s, t, c in NIVEAUX if p >= s][-1]


def pourcentage(elo_actuel):
    """Tend vers 100 % sans l'atteindre : 50 % à 1000, 75 % à 1600, 90 % vers 2400."""
    return min(99.9, round(100 * (1 - .5 ** (ecart(elo_actuel) / 600)), 1))


def niveau():
    """Niveau global : (pourcentage, titre, couleur).

    Il dépend uniquement de l'Elo : enchaîner les grilles ne suffit pas à monter.
    """
    p = pourcentage(elo())
    return (p, *rang(p))


def noter_progres():
    """Ajoute le niveau actuel à la courbe de progression."""
    p = niveau()[0]
    h = historique.charger()
    h["progres"] = h.get("progres", []) + [p]
    _ecrire(h)


def historique_progres():
    return historique.charger().get("progres") or []
