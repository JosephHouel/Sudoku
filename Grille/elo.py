"""Classement Elo du joueur, jauge de niveau et leurs historiques."""
import json
import math
from Grille import historique

DEPART = 400  # comme un débutant sur Chess.com
# Comme sur Chess.com, la grille est un adversaire avec sa propre cote
COTE_GRILLE = {1: 400, 2: 600, 3: 800, 4: 1000}
BONUS_DEFI = 1.25  # gain multiplié en 3 vies ou au chrono max
LENTEUR = {1: 240, 2: 360, 3: 480, 4: 600}  # temps visé au départ (en 9x9), en secondes
ERREUR, AIDE, MALUS_ERREURS = .1, .15, 2  # le malus s'ajoute au-delà de 5 erreurs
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


def facteur_k(elo_actuel):
    """Amplitude des variations : grande au début, puis de plus en plus faible (40 vers 10)."""
    return 10 + 30 * .5 ** (ecart(elo_actuel) / 300)


def sanction(elo_actuel):
    """Poids d'un mauvais temps : nul au départ, puis il grandit sans limite avec le niveau."""
    return ecart(elo_actuel) / 600


def temps_vise(dif, taille, elo_actuel):
    """Se resserre avec le niveau, sans jamais passer sous 35 % du temps de départ."""
    return LENTEUR[dif] * max(.5, (taille / 9) ** 2) * (.35 + .65 * .5 ** (ecart(elo_actuel) / 800))


def difficulte_mini(elo_actuel=None):
    """Difficulté la plus basse proposée à ce niveau (1 à 4)."""
    e = elo() if elo_actuel is None else elo_actuel
    return next(dif for seuil, dif in SEUILS if e >= seuil)


def variation(dif, temps, erreurs, aides, taille=9, gagne=True, avancement=0, defi=False, elo_actuel=DEPART):
    """Points gagnés ou perdus sur une partie en solo : K x (résultat - résultat attendu)."""
    attendu = 1 / (1 + 10 ** ((COTE_GRILLE[dif] - elo_actuel) / 400))
    k = facteur_k(elo_actuel)
    if not gagne:  # 3 vies ou chrono max raté : moins on a avancé, plus on perd
        resultat = .3 * min(1, max(0, avancement))
        points = (min(-3, k * (resultat - attendu)) - malus_erreurs(erreurs)) * (1 + sanction(elo_actuel))
    else:
        retard = max(0, temps / temps_vise(dif, taille, elo_actuel) - 1)
        resultat = max(0, 1 - retard - ERREUR * erreurs - AIDE * aides)  # 1 = partie parfaite
        points = k * (resultat - attendu) - malus_erreurs(erreurs)
        if points < 0:
            points *= sanction(elo_actuel)
        points += 3 * max(0, 1 - ecart(elo_actuel) / 300)  # finir une grille encourage les débutants
        if resultat == 1:  # une partie parfaite rapporte toujours au moins 1 point
            points = max(1, points)
        if points > 0 and defi:
            points *= BONUS_DEFI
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


def maj_elo(dif, temps, erreurs, aides, taille=9, gagne=True, avancement=0, defi=False):
    """Met à jour l'Elo et renvoie (nouvel Elo, variation)."""
    resultat = _appliquer(variation(dif if dif in COTE_GRILLE else 2, temps, erreurs, aides, taille, gagne, avancement, defi, elo()))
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
