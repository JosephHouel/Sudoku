"""Profils joueurs : chacun ses sauvegardes, statistiques, succès et réglages."""
import os
import re

RACINE = "Sauvegardes"
MEMO = os.path.join(RACINE, "profil_actuel.txt")
DEFAUT = "Joueur"  # garde les fichiers d'origine, rien n'est perdu


def dossier(nom):
    return RACINE if nom == DEFAUT else os.path.join(RACINE, "profils", nom)


def lister():
    sous = os.path.join(RACINE, "profils")
    autres = sorted(d for d in os.listdir(sous) if os.path.isdir(os.path.join(sous, d))) if os.path.isdir(sous) else []
    return [DEFAUT] + [d for d in autres if d != DEFAUT]


def actuel():
    try:
        with open(MEMO, encoding="utf-8") as f:
            nom = f.read().strip()
        return nom if nom in lister() else DEFAUT
    except OSError:
        return DEFAUT


def valide(nom):
    return bool(re.fullmatch(r"[A-Za-z0-9À-ÿ _-]{1,16}", nom.strip()))


def appliquer(nom):
    """Redirige tous les fichiers du jeu vers le dossier du profil."""
    import Grille.sauvegarde as sauvegarde, Grille.historique as historique, GUI.jeu as jeu
    d = dossier(nom)
    os.makedirs(d, exist_ok=True)
    sauvegarde.JSON_SAUVEGARDES = os.path.join(d, "grilles_sauvegardees.json")
    sauvegarde.JSON_STATS = os.path.join(d, "stats.json")
    historique.FICHIER = os.path.join(d, "historique.json")
    jeu.REGLAGES = os.path.join(d, "reglages.json")
    if not os.path.exists(sauvegarde.JSON_SAUVEGARDES):
        with open(sauvegarde.JSON_SAUVEGARDES, "w", encoding="utf-8") as f:
            f.write("[]")
    with open(MEMO, "w", encoding="utf-8") as f:
        f.write(nom)


def creer(nom):
    nom = nom.strip()
    if valide(nom):
        appliquer(nom)
        return True
    return False
