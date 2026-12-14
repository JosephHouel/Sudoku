"""Écran de jeu commun à toutes les variantes."""
import json, math, random, datetime, re, hashlib
import tkinter as tk
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageTk

from Grille.elo import maj_elo, maj_elo_duel, noter_progres, txt, difficulte_mini
from Grille.historique import charger
from GUI.presse_papiers import copier as copier_texte
from GUI.animations import retour_menu
from GUI.widgets import creer_clavier_numerique
from GUI.boutons import Pastille
from GUI.multi import Multi, rang_txt
from GUI.decorations import creer_cadre
from Grille.historique import enregistrer_partie, est_corrigee, marquer_corrigee
from Grille.duels import enregistrer_duel
from GUI import profils
from Grille import sudoku, windoku, kenken, kakuro, sudoku_chaos
from Grille.sauvegarde import (sauvegarder, compter_parties_terminees, mettre_a_jour_stats,
                              charger_sauvegardes, maj_record, supprimer_sauvegardes)

PUZZLES = "Puzzles/Groupe_de_puzzles.json"
TAG = "jeu"
REGLAGES = "Sauvegardes/reglages.json"
THEMES = {  # le thème « clair » garde le fond d'origine du jeu
    "clair": dict(fond=None, case="#ffffff", verr="#F0F0F0", lien="#d4f6fd", lienverr="#c8dee1",
                  texte="#000000", trait="#000000", noire="#444444"),
    "sombre": dict(fond="#262626", case="#3a3a3a", verr="#2f2f2f", lien="#3f5a6e", lienverr="#35495a",
                   texte="#f2f2f2", trait="#8a8a8a", noire="#0f0f0f"),
    "océan": dict(fond="#EAF4FB", case="#ffffff", verr="#DCEBF7", lien="#BFE0F5", lienverr="#A9CDE6",
                  texte="#12355B", trait="#12355B", noire="#2E4A6B"),
    "forêt": dict(fond="#EFF6EC", case="#ffffff", verr="#E1EFD9", lien="#CBE8B8", lienverr="#B5D6A0",
                  texte="#1D4B2A", trait="#1D4B2A", noire="#35523C"),
}
REGLES = {
    "sudoku": "Remplis la grille avec les chiffres de 1 à 9 : chaque ligne, chaque colonne et chaque bloc 3×3 contient tous les chiffres, une seule fois.",
    "windoku": "Règles du sudoku, plus les 4 carrés verts : chacun doit aussi contenir les chiffres de 1 à 9 une seule fois.",
    "consécutif": "Règles du sudoku. Entre deux cases séparées par une barre noire, les chiffres se suivent (ex. 4 et 5). Sans barre, ils ne se suivent pas.",
    "chaos": "Règles du sudoku, mais les zones ont des formes irrégulières (traits épais) : chaque zone contient aussi 1 à 9 une seule fois.",
    "kenken": "Chaque ligne et chaque colonne contient chaque chiffre une seule fois. Dans chaque cage (traits épais), les chiffres doivent donner le nombre indiqué avec l'opération indiquée.",
    "kakuro": "Remplis les cases blanches avec 1 à 9. Chaque suite de cases a la somme indiquée dans la case noire qui la précède, sans répéter de chiffre.",
    "diagonal": "Règles du sudoku, plus les deux diagonales violettes : chacune doit aussi contenir les chiffres de 1 à 9 une seule fois.",
    "killer": "Règles du sudoku. Les cages en pointillés rouges ne répètent aucun chiffre et leur somme est le petit nombre indiqué en haut à gauche.",
    "16x16": "Remplis la grille avec les chiffres de 1 à 16 : chaque ligne, colonne et bloc 4×4 les contient une seule fois. Tape 1 puis 2 pour écrire 12.",
}
# zones du killer : (case libre, chiffre donné)
TEINTES_CAGES = (("#FFF1B8", "#EBDD9C"), ("#E3D5F7", "#CDBCE6"), ("#FFDCB8", "#EBC49C"),
                 ("#D3F0DA", "#B9DCC2"), ("#F7D6EC", "#E3BCD6"), ("#E6ECC0", "#D0D8A2"))
CLAIRES = {c for paire in TEINTES_CAGES for c in paire} | {"#CDEFC0", "#B5E0A5",
           "#99FF99", "#ffb4b4", "#d99b9b", "#bbebbb"}
class Bascule:
    """Petit interrupteur (get / set) pour les options du jeu."""
    def __init__(self, valeur=False):
        self.v = valeur

    def get(self):
        return self.v

    def set(self, valeur):
        self.v = valeur


TAILLES = {"petite": 0.8, "normale": 1.0, "grande": 1.15}
RETIRER = {1: 40, 2: 48, 3: 56, 4: 60}

def lire_reglages():
    try:
        with open(REGLAGES, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def normaliser(mode):
    mode = mode.lower()
    for mot in ("windoku", "kenken", "kakuro", "16", "cons", "chaos", "diagonal", "killer"):
        if mot in mode:
            return {"16": "16x16", "cons": "consécutif"}.get(mot, mot)
    return "chaos" if "irr" in mode else "sudoku"

CODES = {"sudoku": "S", "windoku": "W", "consécutif": "C", "chaos": "X", "kenken": "K", "kakuro": "A", "16x16": "H", "diagonal": "D", "killer": "L"}
MODES_DEFI = ["sudoku", "windoku", "consécutif", "chaos", "kakuro", "kenken", "16x16"]


def defi_du_jour():
    """Même grille pour tout le monde chaque jour : (mode, difficulté, graine)."""
    auj = datetime.date.today()
    return MODES_DEFI[auj.toordinal() % 7], 2, int(auj.strftime("%Y%m%d"))


def lire_code(texte):
    """Code partagé du genre S2-48213 -> (mode, difficulté, graine), ou None."""
    m = re.fullmatch(r"([SWCXKAHDL])([1-4])-(\d{1,6})", texte.strip().upper())
    return ({v: k for k, v in CODES.items()}[m[1]], int(m[2]), int(m[3])) if m else None


def generer(mode, dif, graine=None):
    if graine is not None:
        random.seed(graine)
    try:
        return _generer(mode, dif)
    finally:
        random.seed()


def remplir_diagonale():
    """Grille de sudoku dont les deux diagonales contiennent aussi 1 à 9."""
    g = [[0] * 9 for _ in range(9)]

    def libre(r, c, v):
        if any(g[r][k] == v or g[k][c] == v for k in range(9)):
            return False
        br, bc = r // 3 * 3, c // 3 * 3
        if any(g[br + a][bc + b] == v for a in range(3) for b in range(3)):
            return False
        return not ((r == c and any(g[k][k] == v for k in range(9))) or
                    (r + c == 8 and any(g[k][8 - k] == v for k in range(9))))

    def rec(p=0):
        if p == 81:
            return True
        r, c = divmod(p, 9)
        chiffres = random.sample(range(1, 10), 9)
        for v in chiffres:
            if libre(r, c, v):
                g[r][c] = v
                if rec(p + 1):
                    return True
                g[r][c] = 0
        return False
    rec()
    return g


def cages_killer(sol):
    """Découpe la grille en cages de 1 à 4 cases voisines sans chiffre répété."""
    libres, cages = set(range(81)), []
    for depart in random.sample(range(81), 81):
        if depart not in libres:
            continue
        cage = [depart]
        libres.discard(depart)
        for _ in range(random.choice([1, 1, 2, 2, 3])):
            pris = {sol[c // 9][c % 9] for c in cage}
            voisins = [v for c in cage for v in ((c - 9, c > 8), (c + 9, c < 72), (c - 1, c % 9 > 0), (c + 1, c % 9 < 8))
                       if v[1] and v[0] in libres and sol[v[0] // 9][v[0] % 9] not in pris]
            if not voisins:
                break
            choisi = random.choice(voisins)[0]
            cage.append(choisi)
            libres.discard(choisi)
        cages.append({"cases": [(c // 9, c % 9) for c in cage], "opération": "+",
                      "résultat": sum(sol[c // 9][c % 9] for c in cage)})
    return cages


def _generer(mode, dif):
    """Renvoie (grille de départ, solution, informations propres à la variante)."""
    vider = RETIRER.get(dif, 48)
    if mode in ("sudoku", "windoku"):
        sol, g = (windoku if mode == "windoku" else sudoku).supprimer_valeur(vider, 9)
        return g, sol, {}
    if mode == "consécutif":
        sol = sudoku.remplir_grille_V2(9)
        barres = [((r, c), (r + a, c + b)) for r in range(9) for c in range(9) for a, b in ((0, 1), (1, 0))
                  if r + a < 9 and c + b < 9 and abs(sol[r][c] - sol[r + a][c + b]) == 1]
        g = [l[:] for l in sol]
        for i in random.sample(range(81), vider):
            g[i // 9][i % 9] = 0
        return g, sol, {"barres": barres}
    if mode == "16x16":
        melange = lambda: [4 * a + b for a in random.sample(range(4), 4) for b in random.sample(range(4), 4)]
        chiffres = random.sample(range(1, 17), 16)
        cols = melange()
        sol = [[chiffres[(4 * (r % 4) + r // 4 + c) % 16] for c in cols] for r in melange()]
        g = [l[:] for l in sol]
        for i in random.sample(range(256), {1: 90, 2: 110, 3: 130, 4: 150}.get(dif, 110)):
            g[i // 16][i % 16] = 0
        return g, sol, {}
    if mode == "chaos":
        while True:
            plan, _ = sudoku_chaos.generer_structure_valide(9)
            vide = [[0] * 9 for _ in range(9)]
            sol = sudoku_chaos.generer_grille_complete(vide, plan, *sudoku_chaos.initialiser_contraintes(vide, plan, 9), 9)
            if sol:
                sol = [l[:] for l in sol]
                return sudoku_chaos.cree_grille_a_resoudre(sol, plan, {1: 32, 2: 40, 3: 46, 4: 52}.get(dif, 40)), sol, {"plan": plan}
    if mode == "diagonal":
        sol = remplir_diagonale()
        g = [l[:] for l in sol]
        for i in random.sample(range(81), {1: 38, 2: 44, 3: 50, 4: 54}.get(dif, 44)):
            g[i // 9][i % 9] = 0
        return g, sol, {}
    if mode == "killer":
        sol = sudoku.remplir_grille_V2(9)
        g = [[0] * 9 for _ in range(9)]
        for i in random.sample(range(81), {1: 30, 2: 22, 3: 14, 4: 8}.get(dif, 22)):
            g[i // 9][i % 9] = sol[i // 9][i % 9]
        return g, sol, {"cages": cages_killer(sol)}
    if mode == "kenken":
        taille, cage_max = {1: (4, 2), 2: (5, 3), 3: (5, 4), 4: (6, 3)}.get(dif, (5, 3))
        while True:
            sol, cages = kenken.generer_grille_KenKen(taille, cage_max)
            if kenken.verifier_unicite_kenken(taille, cages, limite=2):
                return [[0] * taille for _ in range(taille)], sol, {"cages": list(cages.values())}
    final = kakuro.generer_grille_kakuro_9x9_groupes()
    sol = [[v if isinstance(v, int) else 0 for v in l] for l in final]
    part = {1: 0.5, 2: 0.3, 3: 0.15, 4: 0}.get(dif, 0.3)  # part des cases déjà remplies
    blanches = [(r, c) for r in range(9) for c in range(9) if sol[r][c]]
    depart = [[0] * 9 for _ in range(9)]
    for r, c in random.sample(blanches, int(part * len(blanches))):
        depart[r][c] = sol[r][c]
    return depart, sol, {"kakuro": final}

class Jeu(Multi):
    TAG = "jeu"

    def __init__(self, canvas, mode, dif=None, sauv=None, puzzle=None, depart=None, progres=None,
                 graine=None, defi=False, saisie=False, duo=None, adversaires=None, mon_id=0, partie=None):
        self.cv, self.mode, self.dif, self.puzzle = canvas, normaliser(mode), dif, puzzle
        self.temps, self.fini, self.choix, self.modal = 0, False, None, None
        self.fond0, self.reglages, self.saisie = canvas["bg"], lire_reglages(), saisie
        self.duo, self.mon_id = duo, mon_id
        self.adv = {k: {"nom": nom, "n": 0, "present": True, "temps": None} for k, nom in (adversaires or {}).items()}
        self.mon_temps, self.mon_n, self.final_montre, self.signature = None, 0, False, None
        self.theme = self.reglages.get("theme") if self.reglages.get("theme") in THEMES else "clair"
        self.perdu, self.erreurs, self.coups, self.vies = False, 0, 0, 3
        self.pile, self.refaire, self.notes = [], [], {}
        self.aides, self.graine = set(), None
        releve = False  # difficulté augmentée à cause du niveau
        if sauv:
            depart, self.sol, self.info = sauv["grille_actuelle"], sauv.get("grille_solution"), sauv.get("extra") or {}
            self.temps, self.dif = sauv.get("temps", 0), sauv.get("difficulte")
            self.aides = set(sauv.get("cases_aide") or [])
        elif partie:  # grille reçue d'un autre PC (duo en ligne)
            depart, self.sol, self.info = partie
        elif saisie:  # grille tapée par le joueur : on la résoudra à la validation
            depart, self.sol, self.info = [[0] * 9 for _ in range(9)], None, {}
        elif depart:
            self.sol, self.info = None, {}
        else:
            # un code partagé ou le défi du jour gardent leur difficulté : même grille pour tous
            if graine is None and not defi and dif is not None and dif < difficulte_mini():
                self.dif, releve = difficulte_mini(), True
            self.graine = graine if graine is not None else random.randrange(10 ** 5)
            depart, self.sol, self.info = generer(self.mode, self.dif, self.graine)
        self.puzzle = self.puzzle or self.info.get("puzzle")
        self.graine = self.graine if self.graine is not None else self.info.get("graine")
        self.defi = defi or bool(self.info.get("defi"))
        self.record, self.origine, self.joue = None, self.info.get("origine"), 0
        self.source = sauv["date"] if sauv and sauv.get("statut") == "en_cours" else None
        if sauv and sauv.get("statut") == "terminee":
            self.origine, self.temps = sauv["date"], 0
        if self.origine:  # meilleur temps de la partie terminée d'origine
            self.record = next((s["temps"] for s in charger_sauvegardes()
                                if s["date"] == self.origine and s["statut"] == "terminee"), None)
        self.n = len(depart)
        self.val = [int(v or 0) for l in depart for v in l]
        self.verr = set(map(int, sauv["cases_verrouillees"])) if sauv else {i for i, v in enumerate(self.val) if v}
        if progres:
            self.val = [v if i in self.verr else int(progres[i // self.n][i % self.n]) for i, v in enumerate(self.val)]
        self.noires = set()
        if self.mode == "kakuro":
            self.noires = {r * 9 + c for r in range(9) for c in range(9) if isinstance(self.info["kakuro"][r][c], list)}
        self.groupes()
        self.dessiner()
        if self.puzzle and all(self.val) and not self.conflits():  # puzzle déjà fini
            self.fini = True
            self.marquer_resolu()
            self.cv.itemconfig(self.message, text="Grille terminée !")
        if self.puzzle:  # on reprend le chrono et on sauvegarde aussi à la fermeture
            with open(PUZZLES) as f:
                sauve = json.load(f).get(self.groupe(), {})
                self.temps = sauve.get(self.puzzle + "_temps", self.temps)
                self.erreurs = sauve.get(self.puzzle + "_erreurs", 0)
        if self.record is not None:
            self.reponse()
        fenetre = self.cv.winfo_toplevel()
        fenetre.protocol("WM_DELETE_WINDOW", lambda: (self.quitter(), fenetre.destroy()))
        self.appliquer_theme()
        if releve:
            nom = {2: "Moyen", 3: "Difficile", 4: "Très difficile"}[self.dif]
            self.cv.itemconfig(self.message, text=f"Difficulté ajustée à ton niveau : {nom}")
        if self.saisie:
            self.cv.itemconfig(self.message, text="Tape ta grille puis clique sur Valider")
        if self.duo:
            self.total = sum(1 for i in range(len(self.val)) if i not in self.verr and i not in self.noires)
            self.maj_tableau()
            self.creer_chat()
            self.ecouter()
        self.chrono()

    # ---------- règles ----------
    def groupes(self):
        n = self.n
        lignes = [[r * n + c for c in range(n)] for r in range(n)]
        cols = [[r * n + c for r in range(n)] for c in range(n)]
        self.unites, self.sommes = lignes + cols, []
        if self.mode in ("sudoku", "windoku", "consécutif", "16x16", "diagonal", "killer"):
            k = math.isqrt(n)
            self.unites += [[(a + r) * n + b + c for r in range(k) for c in range(k)]
                            for a in range(0, n, k) for b in range(0, n, k)]
        if self.mode == "diagonal":
            self.unites += [[10 * k for k in range(9)], [8 + 8 * k for k in range(9)]]
        if self.mode == "windoku":
            self.unites += [[(a + r) * 9 + b + c for r in range(3) for c in range(3)] for a in (1, 5) for b in (1, 5)]
        if self.mode == "chaos":
            plan = [v for l in self.info["plan"] for v in l]
            self.unites += [[i for i in range(81) if plan[i] == z] for z in set(plan)]
        if self.mode == "kakuro":
            self.unites = []
            for axe, serie in ((0, lignes), (1, cols)):
                for ligne in serie:
                    bloc, somme = [], None
                    for i in ligne + [None]:
                        if i is None or i in self.noires:
                            if bloc:
                                self.unites.append(bloc)
                                self.sommes.append((bloc, somme))
                            bloc = []
                            if i is not None:
                                somme = self.info["kakuro"][i // 9][i % 9][axe]
                        else:
                            bloc.append(i)

    def conflits(self):
        v, n, faux = self.val, self.n, set()
        for u in self.unites:
            faux |= {i for i in u if v[i] and sum(v[j] == v[i] for j in u) > 1}
        for bloc, somme in self.sommes:
            total = sum(v[i] for i in bloc)
            if somme and (total > somme or (all(v[i] for i in bloc) and total != somme)):
                faux |= {i for i in bloc if v[i]}
        for cage in self.info.get("cages", []):
            idx = [r * n + c for r, c in cage["cases"]]
            x = [v[i] for i in idx]
            if self.mode == "killer":
                pris = [a for a in x if a]
                if len(pris) != len(set(pris)) or sum(pris) > cage["résultat"]:
                    faux |= {i for i in idx if v[i]}
            if all(x):
                op, but = cage["opération"], cage["résultat"]
                res = {"+": sum(x), "*": math.prod(x), "-": max(x) - min(x), "/": max(x) / min(x)}.get(op, x[0])
                if res != but:
                    faux |= set(idx)
        if self.mode == "consécutif":
            barres = {(a * 9 + b, c * 9 + d) for (a, b), (c, d) in self.info["barres"]}
            for i in range(81):
                for j in (i + 1 if i % 9 < 8 else None, i + 9 if i < 72 else None):
                    if j is not None and v[i] and v[j] and (abs(v[i] - v[j]) == 1) != ((i, j) in barres):
                        faux |= {i, j}
        return faux

    def cle_grille(self, mode=None, valeurs=None, verr=None, info=None):
        """Identifiant d'une grille : mode, chiffres de départ et contraintes."""
        valeurs = self.val if valeurs is None else valeurs
        verr = self.verr if verr is None else verr
        info = self.info if info is None else info
        contenu = [mode or self.mode, len(valeurs), sorted((i, valeurs[i]) for i in verr),
                   [info.get(k) for k in ("plan", "cages", "barres", "kakuro")]]
        return hashlib.sha1(json.dumps(contenu, sort_keys=True).encode()).hexdigest()

    def deja_faite(self):
        """Cette grille a-t-elle déjà été terminée ?"""
        if self.origine:
            return True
        cle, motif = self.cle_grille(), self.info.get("motif")
        if any(x.get("grille") == cle or (motif and x.get("motif") == motif) for x in charger()["parties"]):
            return True
        # parties terminées avant que l'historique ne retienne les grilles
        return any(s["statut"] == "terminee" and s["type"] != "hitori" and cle == self.cle_grille(
            normaliser(s["type"]), [int(v or 0) for l in s["grille_actuelle"] for v in l],
            set(map(int, s.get("cases_verrouillees") or [])), s.get("extra") or {})
            for s in charger_sauvegardes())

    def avancement(self):
        """Part des cases à remplir qui sont justes (entre 0 et 1)."""
        libres = [i for i in range(len(self.val)) if i not in self.verr and i not in self.noires]
        faux = set() if self.sol else self.conflits()
        justes = sum(1 for i in libres if self.val[i] and (
            self.val[i] == self.sol[i // self.n][i % self.n] if self.sol else i not in faux))
        return justes / len(libres) if libres else 0

    def rater(self):
        """Défaite en 3 vies ou au chrono max : perte d'Elo selon l'avancement."""
        e, d = maj_elo(self.dif, self.temps, self.erreurs, len(self.aides), self.mode, False, self.avancement()) \
            if not self.duo else maj_elo_duel(None, self.erreurs)
        self.cv.itemconfig(self.message, text=self.cv.itemcget(self.message, "text") + f"\nElo {txt(e)} ({txt(d, True)})")

    def resoudre(self):
        """Solution d'un puzzle classique ou windoku (pour le bouton Aide)."""
        v = [self.val[i] if i in self.verr else 0 for i in range(81)]
        voisins = [{j for u in self.unites if i in u for j in u} - {i} for i in range(81)]
        def essayer():
            libres = [(set(range(1, 10)) - {v[j] for j in voisins[i]}, i) for i in range(81) if not v[i]]
            if not libres:
                return True
            poss, i = min(libres, key=lambda t: len(t[0]))
            for x in poss:
                v[i] = x
                if essayer():
                    return True
            v[i] = 0
            return False
        return [v[r * 9:r * 9 + 9] for r in range(9)] if essayer() else None

    # ---------- affichage ----------
    def dessiner(self):
        cv, n = self.cv, self.n
        base = 40 if n == 16 else 80 if n <= 6 else 60
        facteur = TAILLES.get(self.reglages.get("taille"), 1.0)
        t = self.t = int(base * (min(facteur, 1.0) if n == 16 else facteur))  # le 16x16 doit tenir en hauteur
        x0, y0 = (1280 - n * t) // 2, (720 - n * t) // 2 + (10 if n == 16 else 0)
        pos = lambda i: (x0 + i % n * t, y0 + i // n * t)
        self.rects, self.textes, self.nt = [], [], []
        for i in range(n * n):
            x, y = pos(i)
            r = cv.create_rectangle(x, y, x + t, y + t, outline=self.pal()["trait"], tags=TAG)
            s = cv.create_text(x + t // 2, y + t // 2, font=("Century", t // 3), tags=TAG)
            q = cv.create_text(x + t // 2, y + t // 2, font=("Courier", 6 if n == 16 else 9), fill="#555555", tags=TAG)
            self.nt.append(q)
            for item in (r, s, q):
                cv.tag_bind(item, "<Button-1>", lambda e, i=i: self.choisir(i))
            self.rects.append(r)
            self.textes.append(s)
        trait = lambda *p, w=3: cv.create_line(*p, width=w, fill=self.pal()["trait"], tags=(TAG, "trait"))
        cv.create_rectangle(x0, y0, x0 + n * t, y0 + n * t, width=3, outline=self.pal()["trait"], tags=(TAG, "cadre"))
        zones = None
        if self.mode in ("sudoku", "windoku", "consécutif", "16x16", "diagonal", "killer"):
            k = math.isqrt(n)
            zones = [(i // n // k, i % n // k) for i in range(n * n)]
        elif self.mode == "chaos":
            zones = [v for l in self.info["plan"] for v in l]
        elif self.mode == "kenken":
            zones = [0] * (n * n)
            for num, cage in enumerate(self.info["cages"]):
                for r, c in cage["cases"]:
                    zones[r * n + c] = num
                r, c = min(map(tuple, cage["cases"]))
                op = cage["opération"].replace("*", "×").replace("/", "÷")
                cv.create_text(x0 + c * t + 3, y0 + r * t + 2, anchor=tk.NW, text=f"{cage['résultat']:g}{op}",
                               font=("Arial", 13, "bold"), fill=self.pal()["texte"], tags=TAG)
        self.zones = zones
        if zones:
            for i in range(n * n):
                x, y = pos(i)
                if i % n < n - 1 and zones[i] != zones[i + 1]:
                    trait(x + t, y, x + t, y + t)
                if i < n * (n - 1) and zones[i] != zones[i + n]:
                    trait(x, y + t, x + t, y + t)
        if self.mode == "diagonal":
            for fin in ((x0 + n * t, y0 + n * t), (x0 + n * t, y0)):
                cv.create_line(x0, y0 + (n * t if fin[1] == y0 else 0), *fin, fill="#7A5FD0", width=2, tags=TAG)
        if self.mode == "killer":
            ident = {r * n + c: num for num, cage in enumerate(self.info["cages"]) for r, c in cage["cases"]}
            voisines = [set() for _ in self.info["cages"]]
            for i in range(n * n):
                for j in ([i + 1] if i % n < n - 1 else []) + ([i + n] if i < n * (n - 1) else []):
                    voisines[ident[i]].add(ident[j])
                    voisines[ident[j]].add(ident[i])
            teinte = {}  # deux zones voisines n'ont jamais la même couleur
            for num in range(len(voisines)):
                prises = {teinte.get(v) for v in voisines[num] if v != num}
                teinte[num] = next(k for k in range(len(TEINTES_CAGES)) if k not in prises)
            self.teintes = [TEINTES_CAGES[teinte[ident[i]]] for i in range(n * n)]
            meme = lambda r, c, num: 0 <= r < n and 0 <= c < n and ident[r * n + c] == num
            m = 4  # marge du contour à l'intérieur de la zone
            for i in range(n * n):
                (x, y), (r, c), num = pos(i), divmod(i, n), ident[i]
                gauche, droite = (0 if meme(r, c - 1, num) else m), (0 if meme(r, c + 1, num) else m)
                haut, bas = (0 if meme(r - 1, c, num) else m), (0 if meme(r + 1, c, num) else m)
                bords = ((haut, (x + gauche, y + m, x + t - droite, y + m)),
                         (bas, (x + gauche, y + t - m, x + t - droite, y + t - m)),
                         (gauche, (x + m, y + haut, x + m, y + t - bas)),
                         (droite, (x + t - m, y + haut, x + t - m, y + t - bas)))
                for bord, coords in bords:
                    if bord:
                        cv.create_line(*coords, fill="#ffffff", width=2, tags=TAG)  # lisible sur case sombre
                        cv.create_line(*coords, fill="#B00020", width=2, dash=(5, 2), tags=TAG)
            for cage in self.info["cages"]:
                r, c = min(map(tuple, cage["cases"]))
                somme = cv.create_text(x0 + c * t + 3, y0 + r * t + 2, anchor=tk.NW, text=cage["résultat"],
                                       font=("Arial", 10, "bold"), fill="#B00020", tags=TAG)
                fond = cv.create_rectangle(*cv.bbox(somme), fill="#ffffff", outline="", tags=TAG)
                cv.tag_lower(fond, somme)
        for item in self.textes + self.nt:  # les chiffres restent au-dessus des traits
            cv.tag_raise(item)
        if self.mode == "windoku":
            for a in (1, 5):
                for b in (1, 5):
                    cv.create_rectangle(x0 + b * t + 6, y0 + a * t + 6, x0 + (b + 3) * t - 6,
                                        y0 + (a + 3) * t - 6, outline="#4B2FBF", width=3, tags=TAG)
        for (a, b), (c, d) in self.info.get("barres", []):
            x, y = x0 + d * t, y0 + c * t
            if a == c:
                trait(x, y + 20, x, y + t - 20, w=5)
            else:
                trait(x + 20, y, x + t - 20, y, w=5)
        for i in self.noires:
            x, y = pos(i)
            h, v = self.info["kakuro"][i // 9][i % 9]
            cv.create_line(x, y, x + t, y + t, fill="#ffffff", tags=TAG)
            for somme, dx, dy in ((h, 43, 15), (v, 17, 45)):
                if somme:
                    cv.create_text(x + dx, y + dy, text=somme, fill="#ffffff", font=("Arial", 11), tags=TAG)
        self.boutons_gauche()
        self.icones()
        self.selection = cv.create_rectangle(0, 0, 0, 0, outline="#3185ED", width=4, state="hidden", tags=TAG)
        if self.graine is not None:  # code à partager pour rejouer exactement cette grille
            cv.create_text(110, 24, anchor=tk.W, font=("Century", 12, "bold"), tags=(TAG, "code"),
                           text=("Défi du jour · " if self.defi else "") + f"Code {self.code()}")
        self.horloge = cv.create_text(640, 22, font=("Century", 20), tags=TAG)
        self.message = cv.create_text(1140, 54, anchor=tk.N, font=("Bell MT", 14, "bold"), width=240, tags=TAG)
        cv.bind_all("<KeyPress>", self.touche)

    def bouton(self, coord, tag, nom, action, largeur=200, hauteur=76, fond="#E0D4C1"):
        Pastille(self.cv, (coord[0] + largeur // 2, coord[1] + hauteur // 2), largeur, hauteur, nom, action,
                 style="beige" if fond == "#E0D4C1" else "bleu", police=("Cooper Black", 16), tags=(tag,), epaisseur=2)

    def fenetre(self, titre, valider, texte_valider, saisie=False, cacher=False):
        """Petite fenêtre dessinée dans le jeu ; le chrono est en pause tant qu'elle est ouverte."""
        self.choix = None
        self.peindre()
        if cacher:  # la grille est masquée pendant la pause
            a, b = self.cv.coords(self.rects[0]), self.cv.coords(self.rects[-1])
            self.cv.create_rectangle(a[0] - 2, a[1] - 2, b[2] + 2, b[3] + 2, fill=self.cv["bg"], width=3, tags="fenetre")
        creer_cadre(canvas=self.cv, coord=(430, 240), largeur=420, hauteur=240, couleur="#4373A3",
                    rayon_coins=20, tag="fenetre")
        self.cv.create_text(640, 285, text=titre, fill="#ffffff", font=("Cooper Black", 20), tags="fenetre")
        entree = None
        if saisie:
            entree = tk.Entry(self.cv, justify="center", font=("Century", 16), relief="flat")
            self.cv.create_window(640, 345, window=entree, width=340, height=40, tags="fenetre")
            entree.focus_set()
        def fermer(ok):
            nom = entree.get() if entree else None
            self.cv.delete("fenetre", "fenetre_oui", "fenetre_non")
            if entree:
                entree.destroy()
            self.cv.focus_set()
            self.modal = None
            self.en_pause = False
            self.maj_pause()
            if ok:
                valider(nom) if saisie else valider()
        self.modal = fermer
        self.bouton((455, 385), "fenetre_oui", texte_valider, lambda: fermer(True), 175, 65, "#5C8DBD")
        self.bouton((650, 385), "fenetre_non", "Annuler", lambda: fermer(False), 175, 65, "#5C8DBD")

    def peindre(self):
        """Recalcule toutes les couleurs à partir de l'état : rien ne se perd après un clic."""
        if self.choix is None:
            self.cv.itemconfig(self.selection, state="hidden")
        else:  # cadre dessiné par-dessus la grille pour rester entier
            self.cv.coords(self.selection, *self.cv.coords(self.rects[self.choix]))
            self.cv.itemconfig(self.selection, state="normal")
            self.cv.tag_raise(self.selection)
        if self.choix is None:
            self.cv.delete("clavier_num")
        T = self.pal()
        faux, n = (self.conflits() if self.verif.get() else set()), self.n
        liees = set()
        if self.choix is not None:
            liees = {j for u in self.unites if self.choix in u for j in u}
        self.griser_clavier()
        for i, (r, s) in enumerate(zip(self.rects, self.textes)):
            if i in self.noires:
                couleur = T["noire"]
            else:
                couleur = T["verr"] if i in self.verr else T["case"]
                if self.mode == "windoku" and i // n in (1, 2, 3, 5, 6, 7) and i % n in (1, 2, 3, 5, 6, 7):
                    couleur = "#B5E0A5" if i in self.verr else "#CDEFC0"  # vert clair
                if self.mode == "diagonal" and (i // n == i % n or i // n + i % n == n - 1):
                    couleur = "#C8D6EA" if i in self.verr else "#DDE8F8"
                if self.mode == "killer":
                    couleur = self.teintes[i][i in self.verr]
                if i in self.aides:
                    couleur = "#99FF99"
                if i in liees:
                    # en windoku le thème forêt (liens verts) se confondrait avec les carrés : bleu pâle
                    L = THEMES["clair"] if self.mode == "windoku" and self.theme == "forêt" else T
                    couleur = L["lienverr"] if i in self.verr else L["lien"]
                if i in faux:
                    couleur = "#d99b9b" if i in self.verr else "#ffb4b4"
                if self.fini and not self.perdu:
                    couleur = "#bbebbb"
            self.cv.itemconfig(r, fill=couleur, outline=T["trait"])
            claire = couleur in CLAIRES  # chiffres sombres sur les cases de couleur vive

            meme = self.choix is not None and self.val[i] == self.val[self.choix]
            self.cv.itemconfig(s, text=self.val[i] or "", fill="#1560BD" if meme else "#000000" if claire else T["texte"])
            k = 4 if n > 9 else 3
            note = self.notes.get(i) if not self.val[i] else None
            self.cv.itemconfig(self.nt[i], text="" if not note else "\n".join(
                "".join(f"{d:>2}" if d in note else "  " for d in range(r0 + 1, min(r0 + k, n) + 1))
                for r0 in range(0, n, k)))

    # ---------- actions ----------
    def choisir(self, i):
        self.cv.focus_set()  # reprend le clavier si on écrivait dans le chat
        if i not in self.noires and not self.fini and not self.modal:
            self.choix = i
            if not self.cv.find_withtag("clavier_num"):
                self.clavier = creer_clavier_numerique(canvas=self.cv, coord=(980, 150 if self.record is None else 312), largeur=250, hauteur=400, case=None,
                                        cases=None, valeur_max=self.n, couleur_nombres_normale="#000000",
                                        couleur_nombres_indication="#3185ED", action=self.taper)
            self.peindre()

    def etat(self):
        return list(self.val), {k: set(v) for k, v in self.notes.items()}, set(self.aides)

    def snap(self):
        self.pile.append(self.etat())
        self.refaire.clear()

    def historique(self, source, cible):
        """Annuler / Rétablir."""
        if self.fini or self.modal or not source:
            return
        cible.append(self.etat())
        self.val, self.notes, self.aides = source.pop()
        self.apres_coup()

    def voisins(self, i):
        return {j for u in self.unites if i in u for j in u} - {i}

    def erreur(self):
        if self.saisie:
            return
        mettre_a_jour_stats("erreur")
        self.erreurs += 1
        if self.vies_on.get():
            self.vies -= 1
            self.cv.itemconfig(self.message, text="♥" * self.vies)
            if self.vies <= 0:
                self.fini = self.perdu = True
                self.cv.itemconfig(self.message, text="Perdu !\nPlus de vies")
                self.rater()
                self.enregistrer_temps()

    def activer_vies(self):
        self.vies = 3
        self.cv.itemconfig(self.message, text="♥♥♥" if self.vies_on.get() else "")
        self.maj_icones()

    def ecrire(self, v):
        i = self.choix
        if i is None or self.fini or i in self.verr or i in self.aides:
            return
        self.snap()
        self.coups += 1
        self.options_figees(True)  # vies et chrono max se choisissent avant de jouer
        if self.notes_on.get() and v:
            if not self.val[i]:
                self.notes.setdefault(i, set()).symmetric_difference_update({v})
            self.peindre()
            return
        if v != self.val[i]:
            self.val[i] = v
            self.notes.pop(i, None)
            if v:
                for j in self.voisins(i):
                    self.notes.get(j, set()).discard(v)
                if i in self.conflits():
                    self.erreur()
        self.apres_coup()

    def limite(self):
        """Durée maximale du mode « Chrono max », selon la difficulté (en secondes)."""
        base = {1: 180, 2: 300, 3: 420, 4: 540}.get(self.dif, 300)  # pour une grille 9x9
        return max(60, round(base * (self.n / 9) ** 2 / 15) * 15)

    def boutons_gauche(self):
        if self.duo:  # pas d'aide ni de sauvegarde en duo
            actions = [("Abandonner", self.retour)]
        elif self.saisie:
            actions = [("Valider", self.valider_saisie), ("Effacer", self.effacer_saisie), ("Retour", self.retour)]
        else:
            actions = [("Aide", self.aide), ("Sauvegarder", self.sauver),
                       ("Recommencer", self.recommencer), ("Retour", self.retour)]
            if self.puzzle:
                actions = actions[2:]  # ni aide ni bouton sauvegarder : tout est automatique
        haut = 360 - (len(actions) * 125 - 49) // 2  # boutons centrés en hauteur
        for num, (nom, action) in enumerate(actions):
            self.bouton((60, haut + num * 125), f"jeu_bouton{num}", nom, lambda f=action: self.modal or f())

    def valider_saisie(self):
        """Vérifie la grille tapée, la résout, puis lance la partie."""
        if self.conflits():
            self.cv.itemconfig(self.message, text="Des chiffres se répètent")
            return
        self.verr = {i for i, v in enumerate(self.val) if v}
        solution = self.resoudre() if self.verr else None
        if not solution:
            self.verr = set()
            self.cv.itemconfig(self.message, text="Cette grille n'a pas de solution")
            return
        self.sol, self.saisie, self.temps, self.joue = solution, False, 0, 0
        self.pile, self.refaire, self.notes, self.choix = [], [], {}, None
        for k in range(4):
            self.cv.delete(f"jeu_bouton{k}")
        self.boutons_gauche()
        self.cv.itemconfig(self.message, text="Grille validée, bonne partie !")
        self.peindre()

    def effacer_saisie(self):
        self.val = [0] * len(self.val)
        self.choix = None
        self.peindre()

    def griser_clavier(self):
        """Grise les chiffres déjà posés partout (plus aucune case à leur donner)."""
        if self.mode in ("kakuro", "16x16") or not self.cv.find_withtag("clavier_num") or not hasattr(self, "clavier"):
            return
        for d in range(1, self.n + 1):
            bouton = self.clavier["boutons"].get(f"bouton{d}")
            if bouton:
                bouton["bouton"].config(state="disabled" if self.val.count(d) >= self.n else "normal")

    def icones(self):
        """Petits boutons ronds : annuler / rétablir en haut à gauche, les autres en haut à droite."""
        cv = self.cv
        self.notes_on, self.verif, self.vies_on, self.limite_on = Bascule(), Bascule(True), Bascule(), Bascule()
        self.en_pause = False
        agir = lambda f: (lambda: None if self.modal else f())
        def rond(x, symbole, action, info, **kw):
            return Pastille(cv, (x, 24), 40, 40, symbole, agir(action), style="ardoise", info=info, tags=(TAG,), **kw)
        self.ic = {"annuler": rond(24, "↶", lambda: self.historique(self.pile, self.refaire), "Annuler (Ctrl+Z)"),
                   "refaire": rond(74, "↷", lambda: self.historique(self.refaire, self.pile), "Rétablir (Ctrl+Y)")}
        liste = [("code", "#", self.copier_code, "Copier le code de la grille"), ("notes", "✎", self.basculer_notes, "Notes au crayon (N)"),
                 ("verif", "✔", self.basculer_verif, "Vérification auto"),
                 ("vies", "♥", self.basculer_vies, "Mode 3 vies"), ("chrono", "◷", self.basculer_chrono, "Chrono max"),
                 ("theme", "◐", self.changer_theme, "Thème"),
                 ("regles", "ℹ", self.regles, "Règles")]
        if self.puzzle:  # pas de code à partager pour un puzzle
            liste = [b for b in liste if b[0] != "code"]
        for k, (nom, symbole, action, info) in enumerate(liste):
            self.ic[nom] = rond(1256 - 48 * (len(liste) - k), symbole, action, info)

        def dessin(cx, cy, tag):  # logo pause (deux barres) ou lecture (triangle)
            self.p_barres = [cv.create_rectangle(cx + d, cy - 9, cx + d + 5, cy + 9, fill="#ffffff", outline="#ffffff", tags=tag)
                             for d in (-8, 3)]
            self.p_lecture = cv.create_polygon(cx - 6, cy - 10, cx - 6, cy + 10, cx + 10, cy, fill="#ffffff",
                                               outline="#ffffff", tags=tag, state="hidden")
        self.ic["pause"] = Pastille(cv, (1256, 24), 40, 40, " ", lambda: self.pause(), style="ardoise", info="Pause / reprendre (P)",
                                    tags=(TAG,), dessin=dessin)
        self.maj_icones()

    def copier_code(self):
        if self.graine is None:
            return self.dire("Cette grille n'a pas de code (puzzle, grille tapée ou ancienne sauvegarde).")
        if not copier_texte(self.cv, self.code()):
            return self.dire(f"Copie impossible. Code de la grille : {self.code()}")
        self.dire(f"Code {self.code()} copié ! Envoie-le à un pote : il le tape dans « Partie personnalisée ».")

    def maj_icones(self):
        for nom, interrupteur in (("notes", self.notes_on), ("verif", self.verif), ("vies", self.vies_on),
                                  ("chrono", self.limite_on)):
            self.ic[nom].actif = interrupteur.get()
            self.ic[nom].peindre()

    def maj_pause(self):
        if hasattr(self, "p_barres"):
            for item in self.p_barres:
                self.cv.itemconfig(item, state="hidden" if self.en_pause else "normal")
            self.cv.itemconfig(self.p_lecture, state="normal" if self.en_pause else "hidden")

    def options_figees(self, fige):
        for nom in ("vies", "chrono"):
            self.ic[nom].desactive = fige
            self.ic[nom].peindre()

    def basculer_notes(self):
        self.notes_on.set(not self.notes_on.get())
        self.maj_icones()

    def basculer_verif(self):
        self.verif.set(not self.verif.get())
        self.maj_icones()
        self.peindre()

    def basculer_vies(self):
        if not self.coups:
            self.vies_on.set(not self.vies_on.get())
            self.activer_vies()

    def basculer_chrono(self):
        if not self.coups:
            self.limite_on.set(not self.limite_on.get())
            self.debut_chrono = self.temps  # le compte à rebours part de l'activation
            t = self.limite() if self.limite_on.get() else self.temps
            self.cv.itemconfig(self.horloge, text=f"{t // 60:02d}:{t % 60:02d}")
            self.cv.itemconfig(self.message, text=f"Chrono max : {t // 60:02d}:{t % 60:02d}" if self.limite_on.get() else "")
            self.maj_icones()

    def basculer_reponse(self):
        self.cv.config(cursor="")
        self.voir.set(not self.voir.get())
        if self.voir.get():
            marquer_corrigee(self.cle_grille())
        self.reponse()

    def pal(self):
        palette = dict(THEMES[self.theme])
        palette["fond"] = palette["fond"] or self.fond0
        return palette

    def appliquer_theme(self):
        T = self.pal()
        self.cv.config(bg=T["fond"])
        self.cv.itemconfig("trait", fill=T["trait"])
        self.cv.itemconfig("cadre", outline=T["trait"])
        self.cv.itemconfig("code", fill=T["texte"])
        for item in (self.horloge, self.message):
            self.cv.itemconfig(item, fill=T["texte"])
        if self.record is not None and hasattr(self, "voir"):
            self.reponse()
        self.peindre()

    def changer_theme(self):
        noms = list(THEMES)
        self.theme = noms[(noms.index(self.theme) + 1) % len(noms)]
        self.memoriser()
        self.appliquer_theme()

    def memoriser(self):
        reglages = {**lire_reglages(), "theme": self.theme}
        with open(REGLAGES, "w", encoding="utf-8") as f:
            json.dump(reglages, f)

    def code(self):
        return f"{CODES[self.mode]}{self.dif}-{self.graine}"

    def serie(self):
        """Nombre de jours de suite où le défi du jour a été réussi."""
        r, auj = lire_reglages(), datetime.date.today()
        if r.get("dernier_defi") != auj.isoformat():
            hier = (auj - datetime.timedelta(days=1)).isoformat()
            r["serie"] = r.get("serie", 0) + 1 if r.get("dernier_defi") == hier else 1
            r["dernier_defi"] = auj.isoformat()
            with open(REGLAGES, "w", encoding="utf-8") as f:
                json.dump(r, f)
        return r["serie"]

    def regles(self):
        if self.modal:
            return
        self.choix = None
        self.peindre()
        creer_cadre(canvas=self.cv, coord=(400, 190), largeur=480, hauteur=300, couleur="#4373A3",
                    rayon_coins=20, tag="fenetre")
        self.cv.create_text(640, 228, text=f"Règles - {self.mode}", fill="#ffffff",
                            font=("Cooper Black", 18), tags="fenetre")
        self.cv.create_text(640, 328, width=420, fill="#ffffff", font=("Century", 11), tags="fenetre",
                            text=REGLES[self.mode] + "\n\nRaccourcis : P pause · N notes · H aide\n"
                                 "Ctrl+Z annuler · Ctrl+Y rétablir")
        def fermer(ok):
            self.cv.delete("fenetre", "fenetre_oui")
            self.modal = None
        self.modal = fermer
        self.bouton((540, 420), "fenetre_oui", "Fermer", lambda: fermer(True), 200, 55, "#5C8DBD")

    def pause(self):
        if self.duo:
            return
        if self.en_pause and self.modal:  # la même icône reprend la partie
            self.modal(False)
        elif not self.fini and not self.modal:
            self.en_pause = True
            self.maj_pause()
            self.fenetre("Pause", lambda: None, "Reprendre", cacher=True)

    def confettis(self, etape=0):
        if not self.cv.find_withtag(self.horloge):
            return
        if etape == 0:
            couleurs = ["#E74C3C", "#F1C40F", "#2ECC71", "#3498DB", "#9B59B6", "#E67E22"]
            self.conf = [[random.randint(330, 950), random.randint(-300, 0), random.uniform(4, 8),
                          self.cv.create_rectangle(0, 0, 9, 5, fill=random.choice(couleurs), outline="",
                                                   tags=(TAG, "confetti"))] for _ in range(90)]
        for c in self.conf:
            c[1] += c[2]
            self.cv.coords(c[3], c[0], c[1], c[0] + 9, c[1] + 5)
        if etape < 90:
            self.cv.after(33, self.confettis, etape + 1)
        else:
            self.cv.delete("confetti")

    def touche(self, e):
        if e.widget is getattr(self, "chat_entree", None):  # on écrit dans le chat, pas dans la grille
            return
        i, n = self.choix, self.n
        if self.modal:
            if e.keysym in ("Return", "Escape"):
                self.modal(e.keysym == "Return")
            return
        ctrl, k = e.state & 4, e.keysym.lower()
        if ctrl and k in ("z", "y"):
            self.historique(*((self.pile, self.refaire) if k == "z" else (self.refaire, self.pile)))
            return
        if not ctrl and k in ("p", "n", "h"):
            {"p": self.pause, "h": self.aide, "n": self.basculer_notes}[k]()
            return
        if i is None:
            return
        fleches = {"Left": -1, "Right": 1, "Up": -n, "Down": n}
        if e.keysym in fleches:
            j = (i + fleches[e.keysym]) % (n * n)
            self.choisir(j)
        elif e.keysym in ("BackSpace", "Delete"):
            self.taper("suppr")
        elif e.keysym == "Escape":
            self.choix = None
            self.peindre()
        elif e.char and e.char in "0123456789":
            self.taper(e.char)

    def taper(self, touche):
        """Touche du clavier physique ou du clavier à l'écran."""
        i = self.choix
        if i is None:
            return
        if touche == "suppr":
            self.ecrire(0)
            return
        double = int(f"{self.val[i]}{touche}")
        v = double if self.n == 16 and self.val[i] and double <= 16 else int(touche)
        if 0 < v <= self.n:
            self.ecrire(v)

    def apres_coup(self):
        if self.duo:
            self.mon_n = sum(1 for i, v in enumerate(self.val) if v and i not in self.verr and i not in self.noires)
            self.duo.envoyer({"type": "prog", "n": self.mon_n})
            self.maj_tableau()
        if self.puzzle:
            self.progression(self.val)
        if not self.saisie and all(v or i in self.noires for i, v in enumerate(self.val)) and not self.conflits():
            self.victoire()
        self.peindre()

    def victoire(self):
        self.fini, self.choix = True, None
        if self.duo:
            self.mon_temps, self.mon_n = self.temps, self.total
            self.duo.envoyer({"type": "fini", "temps": self.temps})
        self.recap = (f"Grille terminée !\n{self.temps // 60:02d}:{self.temps % 60:02d} · "
                      f"{self.erreurs} erreur(s) · {len(self.aides)} aide(s)")
        serie = self.serie() if self.defi else 0
        if self.defi:
            self.recap += f"\nSérie : {serie} jour(s)"
        if self.graine is not None and not self.puzzle:
            classement = enregistrer_duel(self.code(), profils.actuel(), self.temps)
            if len(classement) > 1:
                self.cv.after(200, lambda: self.dire("Duel " + self.code() + " : " + " · ".join(
                    f"{k + 1}. {nom} {t // 60:02d}:{t % 60:02d}" for k, (nom, t) in enumerate(classement[:4]))))
        if not self.puzzle or self.info.get("motif"):
            cle, refaite = self.cle_grille(), self.deja_faite()
            battu = self.record is not None and self.temps < self.record and not est_corrigee(cle)
            nouveaux = enregistrer_partie(self.mode, self.dif, self.temps, self.erreurs, len(self.aides),
                                          self.defi, serie, battu,
                                          self.vies_on.get(), self.limite_on.get(), self.info.get("motif"),
                                          cle, refaite)
            if not refaite:
                if self.duo:  # en duel, seule la place compte
                    e, d = maj_elo_duel([l["moi"] for l in self.lignes()[0]].index(True), self.erreurs)
                else:
                    e, d = maj_elo(self.dif, self.temps, self.erreurs, len(self.aides), self.mode,
                                   defi=self.vies_on.get() or self.limite_on.get())
                self.recap += f"\nElo {txt(e)} ({txt(d, True)})"
                if self.duo:
                    self.duo.envoyer({"type": "elo", "elo": e})
            noter_progres()
            if nouveaux:
                self.recap += f"\n★ {len(nouveaux)} succès débloqué(s)"
        if self.duo:
            self.maj_tableau()
            k = [l["moi"] for l in self.lignes()[0]].index(True)
            self.recap = ("Tu gagnes le duo !" if k == 0 else f"Tu termines {rang_txt(k)} !") + "\n" + self.recap
            if self.duo.role == "hote" and any(a["temps"] is None and a["present"] for a in self.adv.values()):
                self.recap += "\nReste connecté : le classement se complète chez tout le monde."
            self.verifier_fin()
        self.cv.itemconfig(self.message, text=self.recap)
        self.confettis()
        n = self.n
        self.sol = [self.val[r * n:r * n + n] for r in range(n)]
        mettre_a_jour_stats("temps_termine", quantite=self.temps)
        mettre_a_jour_stats("chronometrees")
        self.enregistrer_temps()
        niveau = {1: "facile", 2: "moyen", 3: "difficile", 4: "tres_difficile"}.get(self.dif)
        mettre_a_jour_stats("termine", niveau)
        if self.puzzle:
            self.marquer_resolu()
        self.oublier_en_cours()
        if self.record is None:
            self.enregistrer(f"Partie terminée n°{compter_parties_terminees() + 1}", "terminee")
        elif self.temps < self.record:
            self.record = self.temps
            maj_record(date=self.origine, temps=self.temps)
            note = "\n(sans Recordman : correction déjà ouverte)" if est_corrigee(self.cle_grille()) else ""
            self.cv.itemconfig(self.message, text="Nouveau record !\n" + self.recap + note)
            self.reponse()
            self.cv.after(10, self.clignoter)

    def aide(self):
        if self.fini or self.puzzle or self.duo:
            return
        self.sol = self.sol or self.resoudre()
        self.snap()
        cibles = [i for i, v in enumerate(self.val)
                  if i not in self.noires and i not in self.verr and self.sol and v != self.sol[i // self.n][i % self.n]]
        if not cibles:
            self.cv.itemconfig(self.message, text="Pas d'aide disponible")
            return
        remplies = [i for i in cibles if self.val[i]]
        i = self.choix if self.choix in cibles else random.choice(remplies or cibles)
        self.val[i] = self.sol[i // self.n][i % self.n]
        self.aides.add(i)
        mettre_a_jour_stats("aide")
        self.apres_coup()

    def enregistrer(self, nom, statut):
        n = self.n
        valeurs = [v if statut == "en_cours" or i in self.verr else 0 for i, v in enumerate(self.val)]
        date = datetime.datetime.now().strftime("%d/%m/%Y - %Hh %Mmin %Ss")
        if statut == "en_cours":
            self.source = date
        sauvegarder(nom=nom, grille_actuelle=[valeurs[r * n:r * n + n] for r in range(n)],
                    grille_complete=self.sol, cases_verr_indices=sorted(self.verr),
                    indices_cases_aide=sorted(self.aides) if statut == "en_cours" else [],
                    temps=self.temps, date=date,
                    type_grille=self.mode, statut=statut, difficulte=self.dif,
                    extra={**self.info, "puzzle": self.puzzle, "origine": self.origine if statut == "en_cours" else None,
                           "graine": self.graine, "defi": self.defi})

    def sauver(self):
        def valider(nom):
            self.oublier_en_cours()  # remplace la sauvegarde précédente de cette partie
            self.enregistrer(nom.strip() or "Aucun nom", "en_cours")
            self.cv.itemconfig(self.message, text="Partie sauvegardée")
            self.cv.after(2500, lambda: self.fini or self.cv.itemconfig(self.message, text=""))
        self.fenetre("Nom de la sauvegarde", valider, "Sauvegarder", saisie=True)

    def clignoter(self, etape=0):
        """Jaune clignotant à 1 Hz (0,5 s allumé, 0,5 s éteint) pendant 4 s."""
        if not self.cv.find_withtag(self.horloge):
            return
        self.peindre()
        if etape < 8:
            if etape % 2 == 0:
                for i, r in enumerate(self.rects):
                    if i not in self.noires:
                        self.cv.itemconfig(r, fill="#FFE600")
            self.cv.after(500, self.clignoter, etape + 1)

    def reponse(self):
        """Meilleur temps, case à cocher et mini grille réponse en haut à droite."""
        self.sol = self.sol or self.resoudre()
        self.cv.delete("reponse")
        if not hasattr(self, "voir"):
            self.voir = Bascule(False)
        self.cv.coords(self.message, 160, 56)
        self.cv.create_text(1130, 68, text=f"Meilleur temps : {self.record // 60:02d}:{self.record % 60:02d}",
                            fill=self.pal()["texte"], font=("Century", 15, "bold"), tags=(TAG, "reponse"))
        Pastille(self.cv, (1130, 94), 230, 28, "Réponse visible" if self.voir.get() else "Réponse masquée",
                 self.basculer_reponse, style="bleu", police=("Century", 10, "bold"), tags=(TAG, "reponse"), epaisseur=2)
        n = self.n
        c = 12 if n == 16 else 21
        cote = n * c
        image = Image.new("RGB", (cote + 1, cote + 1), "white")
        d = ImageDraw.Draw(image)
        try:
            police = ImageFont.load_default(size=c - 6 if n == 16 else 14)
        except TypeError:  # ancienne version de Pillow
            police = ImageFont.load_default()
        for i in range(n * n):
            x, y = i % n * c, i // n * c
            d.rectangle((x, y, x + c, y + c), fill="#444444" if i in self.noires else None, outline="#999999")
            if i not in self.noires and self.sol:
                d.text((x + c / 2, y + c / 2), str(self.sol[i // n][i % n]), fill="black", font=police, anchor="mm")
        if self.zones:
            z = self.zones
            for i in range(n * n):
                x, y = i % n * c, i // n * c
                if i % n < n - 1 and z[i] != z[i + 1]:
                    d.line((x + c, y, x + c, y + c), fill="black", width=2)
                if i < n * (n - 1) and z[i] != z[i + n]:
                    d.line((x, y + c, x + c, y + c), fill="black", width=2)
        d.rectangle((0, 0, cote, cote), outline="black", width=2)
        if not self.voir.get():
            image = image.filter(ImageFilter.GaussianBlur(5))
            d = ImageDraw.Draw(image)
            m = cote // 2
            d.ellipse((m - 45, m - 25, m + 45, m + 25), outline="black", width=5)
            d.ellipse((m - 12, m - 12, m + 12, m + 12), fill="black")
            d.line((m - 40, m + 38, m + 40, m - 38), fill="black", width=7)
        self.photo = ImageTk.PhotoImage(image, master=self.cv)
        self.cv.create_image(1130, 120, anchor=tk.N, image=self.photo, tags=(TAG, "reponse"))

    def enregistrer_temps(self):
        """Ajoute au temps de jeu total les secondes pas encore comptées."""
        if self.joue > 0:
            mettre_a_jour_stats("temps_total", quantite=self.joue)
            self.joue = 0

    def quitter(self):
        if self.duo and not self.fini and any(a["present"] for a in self.adv.values()):
            self.fini = True
            maj_elo_duel(None, self.erreurs)  # abandon
        if self.duo:
            self.duo.fermer()
        self.enregistrer_temps()
        if self.puzzle:
            self.progression(self.val)

    def oublier_en_cours(self):
        if self.source:
            supprimer_sauvegardes(indices=[i for i, s in enumerate(charger_sauvegardes())
                                           if s["date"] == self.source and s["statut"] == "en_cours"])
            self.source = None

    def groupe(self):
        if self.info.get("motif"):
            return "Motifs"
        return "Windoku" if self.mode == "windoku" else "Classique"

    def progression(self, valeurs):
        with open(PUZZLES) as f:
            data = json.load(f)
        groupe = self.groupe()
        data.setdefault(groupe, {})[self.puzzle + "_temps"] = self.temps
        data[groupe][self.puzzle + "_erreurs"] = self.erreurs
        data[groupe][self.puzzle + "_progression"] = [valeurs[r * self.n:(r + 1) * self.n] for r in range(self.n)]
        with open(PUZZLES, "w") as f:
            json.dump(data, f)

    def marquer_resolu(self):
        with open(PUZZLES) as f:
            data = json.load(f)
        groupe = data.setdefault(self.groupe(), {})
        if not groupe.get(self.puzzle + "_resolu"):
            groupe[self.puzzle + "_resolu"] = True
            with open(PUZZLES, "w") as f:
                json.dump(data, f)
            mettre_a_jour_stats("puzzle")

    def recommencer(self):
        def valider():
            self.val = [v if i in self.verr else 0 for i, v in enumerate(self.val)]
            self.aides, self.fini, self.perdu, self.temps = set(), False, False, 0
            self.debut_chrono = 0
            self.notes, self.pile, self.refaire, self.erreurs, self.coups, self.vies = {}, [], [], 0, 0, 3
            self.options_figees(False)
            self.maj_icones()
            self.cv.itemconfig(self.message, text="")
            if self.puzzle:
                self.progression(self.val)
            self.peindre()
        self.fenetre("Effacer tes réponses ?", valider, "Recommencer")

    def chrono(self):
        if not self.cv.find_withtag(self.horloge):
            return
        limite = self.limite() if self.limite_on.get() else None
        ecoule = self.temps - getattr(self, "debut_chrono", 0)
        affiche = max(limite - ecoule, 0) if limite else self.temps
        self.cv.itemconfig(self.horloge, text=f"{affiche // 60:02d}:{affiche % 60:02d}")
        if limite and ecoule >= limite and not self.fini:
            self.fini = self.perdu = True
            self.cv.itemconfig(self.message, text="Temps écoulé !")
            self.rater()
            self.enregistrer_temps()
            self.peindre()
        if not self.fini and not self.modal:
            self.temps += 1
            self.joue += 1
        self.cv.after(1000, self.chrono)

    def retour(self):
        if getattr(self, "chat_entree", None):
            self.chat_entree.destroy()
        if self.duo:
            self.duo.envoyer({"type": "abandon"})
        self.quitter()
        self.cv.delete("infobulle")
        self.cv.config(bg=self.fond0)
        if self.puzzle:
            self.cv.winfo_toplevel().protocol("WM_DELETE_WINDOW", self.cv.winfo_toplevel().destroy)
        self.cv.unbind_all("<KeyPress>")
        retour_menu(canvas=self.cv, tags_ou_ids=[TAG, "clavier_num", *[f"jeu_bouton{i}" for i in range(4)]])
        if self.puzzle or self.info.get("motif"):
            from GUI.menu_puzzles import aller_puzzle
            aller_puzzle(self.cv)
