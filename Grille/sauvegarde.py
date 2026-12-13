import json 

JSON_SAUVEGARDES = "Sauvegardes/grilles_sauvegardees.json"


def charger_sauvegardes() -> list:

    try:
        lecture=open(
            file=JSON_SAUVEGARDES, 
            mode="r"
        )
        sauv: list = json.load(fp=lecture)
        lecture.close()
    except:
        sauv: list = []
    return sauv


def compter_parties_terminees() -> int:
    sauvegardes: list = charger_sauvegardes()
    nb_partie_terminee: int = 0
    for sauv in sauvegardes:
        if sauv["statut"] == "terminee":
            nb_partie_terminee += 1
    return nb_partie_terminee


def modifier_sauvegardes(fonction):
    def fonction_modifiee(**arguments):
        sauv: list = charger_sauvegardes()
        sauv: list = fonction(
            sauv=sauv, 
            **arguments
        )
        fich = open(
            file=JSON_SAUVEGARDES, 
            mode="w"
        )
        json.dump(
            obj=sauv, 
            fp=fich, 
            indent=2, 
            sort_keys=True
        )
        fich.close()
    return fonction_modifiee


@modifier_sauvegardes
def sauvegarder(
    sauv: list,
    nom: str, 
    grille_actuelle: list[list[str]], 
    grille_complete: list[list[str]],
    cases_verr_indices: list[int], 
    indices_cases_aide,
    temps: int, 
    date: str, 
    type_grille: str, 
    statut: str, 
    difficulte: int,
    extra: dict = None
) -> list:
    
    donnee: dict[str, str | list[list[str]] | list[int] | int | list] = {
        "nom" : nom,
        "date" : date,
        "type" : type_grille,
        "grille_actuelle" : grille_actuelle,
        "grille_solution" : grille_complete,
        "cases_verrouillees" : cases_verr_indices,
        "cases_aide" : indices_cases_aide,
        "temps" : temps, 
        "statut" : statut, 
        "difficulte" : difficulte,
        "extra" : extra
    }
    
    sauv.insert(0, donnee)
    return sauv


@modifier_sauvegardes
def maj_record(sauv: list, date: str, temps: int) -> list:
    for partie in sauv:
        if partie["date"] == date and partie["statut"] == "terminee":
            partie["temps"] = temps
    return sauv


@modifier_sauvegardes
def supprimer_sauvegardes(
    sauv: list, 
    indices: list[int]
) -> list:
    
    for indice in indices:
        if indice < 0:
            indice += len(sauv)
    list(set(indices)).sort(reverse=True) 
    for indice in indices:
        if indice < len(sauv):
            sauv.pop(indice)
    return sauv


def charger_sauvegarde():

    lecture=open(JSON_SAUVEGARDES, "r")
    donnee = json.load(lecture)
    lecture.close()

    if donnee["etat"] == "vide" : 
        return None 
    return donnee


def sauvegarde_partie(nom_fichier, variante, grille_init, grille_actu, grille_complete, temps, aides, erreurs):
    # Blocage du nom réservé aux statistiques
    if nom_fichier.lower() == "stats":
        print("Nom interdit : 'stats' est réservé au système.")
        nouveau = input("Choisis un autre nom : ")
        return sauvegarde_partie(nouveau, variante, grille_init, grille_actu, grille_complete, temps, aides, erreurs)

    # On ajoute le dossier 'saves/' devant le nom et verifie la presence du .json
    if not nom_fichier.endswith(".json"):
        nom_final = "saves/" + nom_fichier + ".json"
    else:
        nom_final = "saves/" + nom_fichier

    # Vérification d'existence
    try:
        # On essaie d'ouvrir pour voir s'il est là
        with open(nom_final, "r"):
            existe = True
    except FileNotFoundError:
        # S'il n'est pas là, c'est parfait, on continue
        existe = False

    # Si le fichier existe, on lance la procédure de confirmation
    if existe:
        while True:
            reponse = input(f"Le fichier {nom_final} existe déjà. Écraser ? (oui/non) : ").lower().strip()
            if reponse == "oui":
                break # On sort de la boucle pour aller écrire le fichier  
            
            if reponse == "non":
                nouveau_nom = input("Entrez un nouveau nom de sauvegarde : ")
                # On relance tout le processus avec le nouveau nom
                return sauvegarde_partie(nouveau_nom, variante, grille_init, grille_actu, grille_complete, temps, aides, erreurs)
            
            print("Veuillez répondre par 'oui' ou 'non'.")

    # Préparation des données dans l'ordre voulu
    donnees = {
        "variante": variante,
        "grille_initiale": grille_init,
        "grille_actuelle": grille_actu,
        "grille_solution" : grille_complete,
        "temps": temps,
        "nombre_aides": aides,
        "nombre_erreurs": erreurs
    }

    # Écriture effective
    try:
        with open(nom_final, "w", encoding="utf-8") as f:
            json.dump(donnees, f, indent=4, ensure_ascii=False)
        print("Sauvegarde réussie !")
        return True
    except Exception as e:
        print(f"Erreur imprévue : {e}")
        return False
    

JSON_STATS = "Sauvegardes/stats.json"


def charger_stats() -> dict:
    stats = dict.fromkeys(["termine", "facile", "moyen", "difficile", "tres_difficile",
                           "erreur", "aide", "puzzle", "temps_total", "temps_termine", "chronometrees"], 0)
    try:
        with open(JSON_STATS, encoding="utf-8") as f:
            stats.update(json.load(f))
    except (OSError, ValueError):
        pass  # fichier absent ou vide : on part de zéro
    return stats


def mettre_a_jour_stats(evenement, niveau=None, quantite=1):
    stats = charger_stats()
    stats[evenement] += quantite
    if niveau:
        stats[niveau] += 1
    with open(JSON_STATS, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=4)


def charger_partie(nom_fichier):
    # On s'assure d'avoir l'extension pour trouver le bon fichier et on rajoute le saves/
    if not nom_fichier.endswith(".json"):
        nom_final = "saves/" + nom_fichier + ".json"
    else:
        nom_final = "saves/" + nom_fichier

    try:
        # On tente d'ouvrir le fichier en mode lecture 
        with open(nom_final, "r", encoding="utf-8") as f:
            # On transforme le texte JSON en dictionnaire Python
            donnees = json.load(f)
        
        print(f"C'est parti ! Chargement de {nom_final} réussi.")
        return donnees

    except FileNotFoundError:
        # Si le fichier a été supprimé entre-temps ou est introuvable
        print(f"Oups, le fichier {nom_final} est introuvable.")
        return None
        
    except json.JSONDecodeError:
        # Si quelqu'un a modifié le fichier à la main et a fait une erreur
        print("Erreur : Le fichier de sauvegarde est corrompu et illisible.")
        return None
        
    except Exception as e:
        # Pour n'importe quel autre souci technique
        print(f"Une erreur bizarre est survenue : {e}")
        return None


def exporter_sauvegardes(chemin: str) -> int:
    """Copie toutes les sauvegardes dans un fichier à envoyer à un ami."""
    sauvegardes = charger_sauvegardes()
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(sauvegardes, f, ensure_ascii=False, indent=2)
    return len(sauvegardes)


def importer_sauvegardes(chemin: str) -> int:
    """Ajoute les sauvegardes d'un fichier exporté (sans doublons) et renvoie combien ont été ajoutées."""
    with open(chemin, encoding="utf-8") as f:
        recues = json.load(f)
    obligatoires = {"nom", "date", "type", "grille_actuelle", "statut"}
    if not isinstance(recues, list):
        raise ValueError("fichier non valide")
    existantes = charger_sauvegardes()
    deja = {(s["date"], s["nom"], s["type"]) for s in existantes}
    nouvelles = [s for s in recues if isinstance(s, dict) and obligatoires <= s.keys()
                 and (s["date"], s["nom"], s["type"]) not in deja]
    with open(JSON_SAUVEGARDES, "w", encoding="utf-8") as f:
        json.dump(nouvelles + existantes, f, ensure_ascii=False)
    return len(nouvelles)
