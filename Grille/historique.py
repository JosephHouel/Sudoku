"""Historique des parties terminées et succès débloqués."""
import json

FICHIER = "Sauvegardes/historique.json"
MODES = ["sudoku", "windoku", "consécutif", "chaos", "kenken", "kakuro", "16x16", "diagonal", "killer", "hitori"]
NOMS_RANGS = ("bronze", "argent", "or", "légende")


def nb(test):
    return lambda p: sum(1 for x in p if test(x))


def parfaite(x):
    return x.get("erreurs") == 0 and x.get("aides") == 0


def chaine(p):
    """Plus longue suite de parties sans erreur ni aide."""
    record = suite = 0
    for x in p:
        suite = suite + 1 if parfaite(x) else 0
        record = max(record, suite)
    return record


def rapide(limite, dif, mode=None, sans_faute=False):
    return nb(lambda x: x["temps"] < limite and (x["dif"] or 0) >= dif and (mode is None or x["mode"] == mode)
              and (not sans_faute or parfaite(x)))


def modes_faits(test=lambda x: True):
    return lambda p: len({x["mode"] for x in p if test(x)} & set(MODES))


def tres_dur(x):
    return x["dif"] == 4 and x["aides"] == 0


serie = lambda p: max((x.get("serie", 0) for x in p), default=0)
# identifiant : (catégorie, titre, description, rang de 0 à 3, objectif, mesure)
SUCCES = {
    "premiere": ("Parcours", "Première grille", "Terminer une grille", 0, 1, len),
    "dix": ("Parcours", "10 grilles", "Terminer 10 grilles", 0, 10, len),
    "cinquante": ("Parcours", "Habitué", "Terminer 50 grilles", 1, 50, len),
    "cent": ("Parcours", "100 grilles", "Terminer 100 grilles", 2, 100, len),
    "mille": ("Parcours", "Légende vivante", "Terminer 1000 grilles", 3, 1000, len),
    "heures": ("Parcours", "Cinquante heures", "Cumuler 50 h de parties finies", 3, 50,
               lambda p: sum(x["temps"] for x in p) // 3600),
    "sans_faute": ("Précision", "Sans faute", "Aucune erreur ni aide", 0, 1, nb(parfaite)),
    "chaine5": ("Précision", "Main sûre", "5 sans-faute d'affilée", 1, 5, chaine),
    "maitre": ("Précision", "Maître", "Très difficile sans aide", 2, 1, nb(tres_dur)),
    "chaine25": ("Précision", "Infaillible", "25 sans-faute d'affilée", 3, 25, chaine),
    "maitre25": ("Précision", "Grand maître", "25 très difficiles sans faute ni aide", 3, 25,
                 nb(lambda x: tres_dur(x) and parfaite(x))),
    "eclair": ("Vitesse", "Éclair", "Moins de 5 min en difficile+", 1, 1, rapide(300, 3)),
    "foudre": ("Vitesse", "Foudre", "Sudoku difficile en moins de 3 min", 2, 1, rapide(180, 3, "sudoku")),
    "reflexe": ("Vitesse", "Réflexe", "Hitori en moins de 30 s", 2, 1, rapide(30, 1, "hitori")),
    "impossible": ("Vitesse", "Hors du temps", "Sudoku très difficile parfait en 4 min", 3, 1,
                   rapide(240, 4, "sudoku", True)),
    "chrono": ("Défis", "Contre la montre", "Gagner avec le chrono max", 1, 1, nb(lambda x: x.get("chrono"))),
    "vies": ("Défis", "Cœurs intacts", "Mode 3 vies sans erreur", 1, 1,
             nb(lambda x: x.get("vies") and x["erreurs"] == 0)),
    "chrono25": ("Défis", "Sablier d'or", "25 victoires au chrono max", 2, 25, nb(lambda x: x.get("chrono"))),
    "kamikaze": ("Défis", "Sans filet", "10 très difficiles : chrono, vies, sans aide", 3, 10,
                 nb(lambda x: x.get("chrono") and x.get("vies") and tres_dur(x))),
    "touche_a_tout": ("Exploration", "Touche-à-tout", "Finir tous les modes", 1, len(MODES), modes_faits()),
    "geant": ("Exploration", "Géant", "Finir un 16x16", 1, 1, nb(lambda x: x["mode"] == "16x16")),
    "polyvalent": ("Exploration", "Polyvalent", "10 grilles dans chaque mode", 2, 10 * len(MODES),
                   lambda p: sum(min(10, sum(x["mode"] == m for x in p)) for m in MODES)),
    "chelem": ("Exploration", "Grand chelem", "Très difficile sans aide partout", 3, len(MODES),
               modes_faits(tres_dur)),
    "defi": ("Régularité", "Défi relevé", "Réussir un défi du jour", 0, 1, nb(lambda x: x.get("defi"))),
    "serie3": ("Régularité", "Régulier", "3 défis du jour de suite", 1, 3, serie),
    "record": ("Régularité", "Recordman", "Battre son meilleur temps (hors Hitori)", 1, 1, nb(lambda x: x.get("record") and x["mode"] != "hitori")),
    "serie7": ("Régularité", "Semaine parfaite", "7 défis du jour de suite", 2, 7, serie),
    "serie100": ("Régularité", "Inarrêtable", "100 défis du jour de suite", 3, 100, serie),
}
def motifs(test=lambda x: True):
    return lambda p: len({x["motif"] for x in p if x.get("motif") and not x["motif"].startswith("hitori") and test(x)})


SUCCES.update({
    "motif1": ("Puzzles", "Esthète", "Finir une grille harmonieuse", 0, 1, motifs()),
    "motif10": ("Puzzles", "Collectionneur", "Finir 10 grilles harmonieuses", 1, 10, motifs()),
    "motif_tous": ("Puzzles", "Galerie complète", "Finir les 24 grilles harmonieuses", 2, 24, motifs()),
    "motif_parfait": ("Puzzles", "Chef-d'œuvre", "Les 24 sans erreur ni aide", 3, 24, motifs(parfaite)),
})
CATEGORIES = list(dict.fromkeys(v[0] for v in SUCCES.values()))


def charger():
    try:
        with open(FICHIER, encoding="utf-8") as f:
            return {"parties": [], "succes": [], **json.load(f)}
    except (OSError, ValueError):
        return {"parties": [], "succes": []}


def comptees(parties, cle=None):
    """Parties qui comptent pour un succès : une grille refaite ne sert qu'à « Recordman »."""
    return parties if cle == "record" else [x for x in parties if not x.get("refaite")]


def est_corrigee(grille):
    return grille in charger().get("corrigees", [])


def marquer_corrigee(grille):
    """Retient que la correction de cette grille a été ouverte."""
    h = charger()
    if grille not in h.get("corrigees", []):
        h["corrigees"] = h.get("corrigees", []) + [grille]
        with open(FICHIER, "w", encoding="utf-8") as f:
            json.dump(h, f)


def enregistrer_partie(mode, dif, temps, erreurs, aides, defi=False, serie=0, record=False,
                       vies=False, chrono=False, motif=None, grille=None, refaite=False):
    """Ajoute la partie à l'historique et renvoie les succès nouvellement débloqués."""
    h = charger()
    h["parties"] = (h["parties"] + [{"mode": mode, "dif": dif, "temps": temps, "erreurs": erreurs,
                                     "aides": aides, "defi": defi, "serie": serie, "record": record,
                                     "vies": vies, "chrono": chrono, "motif": motif,
                                     "grille": grille, "refaite": refaite}])[-5000:]
    gagnes = {k: v[5](comptees(h["parties"], k)) >= v[4] for k, v in SUCCES.items()}
    nouveaux = [k for k, v in gagnes.items() if v and k not in h["succes"]]
    h["succes"] += nouveaux
    with open(FICHIER, "w", encoding="utf-8") as f:
        json.dump(h, f)
    return nouveaux
