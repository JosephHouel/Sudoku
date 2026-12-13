"""Classement entre potes pour une même grille (même code) jouée avec des profils différents."""
import json

FICHIER = "Sauvegardes/duels.json"


def enregistrer_duel(code, joueur, temps):
    """Garde le meilleur temps de chaque joueur pour ce code ; renvoie le classement [(joueur, temps), ...]."""
    try:
        with open(FICHIER, encoding="utf-8") as f:
            donnees = json.load(f)
    except (OSError, ValueError):
        donnees = {}
    liste = donnees.setdefault(code, {})
    if joueur not in liste or temps < liste[joueur]:
        liste[joueur] = temps
    with open(FICHIER, "w", encoding="utf-8") as f:
        json.dump(donnees, f)
    return sorted(liste.items(), key=lambda x: x[1])
