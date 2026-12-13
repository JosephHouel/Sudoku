"""Historique des parties terminées et succès débloqués."""
import json

FICHIER = "Sauvegardes/historique.json"
MODES = ["sudoku", "windoku", "consécutif", "chaos", "kenken", "kakuro", "16x16", "hitori"]
SUCCES = {  # identifiant : (titre, description)
    "premiere": ("Première grille", "Terminer une grille"),
    "sans_faute": ("Sans faute", "Aucune erreur ni aide"),
    "dix": ("10 grilles", "Terminer 10 grilles"),
    "cent": ("100 grilles", "Terminer 100 grilles"),
    "eclair": ("Éclair", "Moins de 5 min en difficile+"),
    "touche_a_tout": ("Touche-à-tout", "Finir tous les modes"),
    "defi": ("Défi relevé", "Réussir un défi du jour"),
    "serie3": ("Régulier", "3 défis du jour de suite"),
    "maitre": ("Maître", "Très difficile sans aide"),
    "record": ("Recordman", "Battre son meilleur temps"),
}


def charger():
    try:
        with open(FICHIER, encoding="utf-8") as f:
            return {"parties": [], "succes": [], **json.load(f)}
    except (OSError, ValueError):
        return {"parties": [], "succes": []}


def enregistrer_partie(mode, dif, temps, erreurs, aides, defi=False, serie=0, record=False):
    """Ajoute la partie à l'historique et renvoie les succès nouvellement débloqués."""
    h = charger()
    h["parties"] = (h["parties"] + [{"mode": mode, "dif": dif, "temps": temps,
                                     "erreurs": erreurs, "aides": aides}])[-300:]
    p = h["parties"]
    gagnes = {"premiere": True, "sans_faute": erreurs == 0 and aides == 0, "dix": len(p) >= 10,
              "cent": len(p) >= 100, "eclair": temps < 300 and (dif or 0) >= 3,
              "touche_a_tout": set(MODES) <= {x["mode"] for x in p}, "defi": defi, "serie3": serie >= 3,
              "maitre": dif == 4 and aides == 0, "record": record}
    nouveaux = [k for k, v in gagnes.items() if v and k not in h["succes"]]
    h["succes"] += nouveaux
    with open(FICHIER, "w", encoding="utf-8") as f:
        json.dump(h, f)
    return nouveaux
