"""Liaison réseau sur le même réseau local : un hôte (joueur 0) et jusqu'à 5 invités, en étoile.
L'hôte relaie à tous les autres les messages reçus ; chaque message porte l'identifiant « de » de son auteur."""
import json
import queue
import secrets
import socket
import threading
import time

PORT = 50555
MAX_INVITES = 5
DUREE_CODE = 10 * 60  # durée de validité d'un code, en secondes


def ip_locale():
    """Adresse de ce PC sur son réseau local (à donner aux amis)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))  # aucun paquet n'est envoyé : sert juste à trouver la bonne interface
            return s.getsockname()[0]
    except OSError:
        try:
            return socket.gethostbyname(socket.gethostname())
        except OSError:
            return "127.0.0.1"


def chercher_hote(code):
    """Demande à tout le réseau local qui a créé la partie portant ce code ; renvoie son adresse ou None."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        s.settimeout(1)
        diffusion = ip_locale().rsplit(".", 1)[0] + ".255"
        for _ in range(4):  # plusieurs essais : un message de ce type peut se perdre
            for cible in ("255.255.255.255", diffusion, "127.0.0.1"):
                try:
                    s.sendto(f"SUDOKU? {code}".encode(), (cible, PORT))
                except OSError:
                    pass
            try:
                while True:
                    reponse, (adresse, _port) = s.recvfrom(64)
                    if reponse == f"SUDOKU! {code}".encode():
                        return adresse
            except OSError:
                pass
    return None


def _ecrire(sock, message):
    try:
        sock.sendall((json.dumps(message) + "\n").encode("utf-8"))
    except OSError:
        pass


def _lignes(sock):
    """Générateur de messages JSON reçus (une ligne = un message) jusqu'à la fermeture de la connexion."""
    tampon = b""
    try:
        while True:
            morceau = sock.recv(65536)
            if not morceau:
                return
            tampon += morceau
            while b"\n" in tampon:
                ligne, tampon = tampon.split(b"\n", 1)
                try:
                    yield json.loads(ligne.decode("utf-8"))
                except ValueError:
                    pass
    except OSError:
        return


class Liaison:
    def __init__(self, role="hote"):
        self.role, self.recus = role, queue.Queue()
        self.clients, self.noms = {}, {}  # côté hôte : identifiant -> socket / nom
        self.sock = self.serveur = None  # côté invité : socket vers l'hôte
        self.mon_id, self.accepte = 0, True
        self.etat, self.erreur = "libre", ""  # libre, attente, connexion, connecte, ferme, erreur
        self.verrou = threading.Lock()
        self.code, self.expiration = "", 0  # côté hôte : code en cours et heure de fin de validité
        self.annonce = None  # côté hôte : répond aux invités qui cherchent la partie

    # ----- hôte -----
    def nouveau_code(self):
        ancien = self.code
        while self.code == ancien:  # tiré au hasard : aucun rapport avec l'adresse IP
            self.code = f"{secrets.randbelow(10**6):06d}"
        self.expiration = time.time() + DUREE_CODE

    def code_valide(self, code):
        return code == self.code and time.time() < self.expiration

    def heberger(self):
        try:
            self.serveur = socket.socket()
            self.serveur.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.serveur.bind(("", PORT))
            self.serveur.listen(MAX_INVITES)
            self.annonce = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.annonce.bind(("", PORT))
            self.annonce.settimeout(0.5)
        except OSError as e:
            self.etat, self.erreur = "erreur", f"Impossible d'ouvrir le port {PORT} : {e}"
            return
        self.nouveau_code()
        self.etat = "attente"
        threading.Thread(target=self._accepter, daemon=True).start()
        threading.Thread(target=self._repondre, daemon=True).start()

    def _repondre(self):
        """Ne répond qu'à ceux qui donnent le bon code, tant que la salle est ouverte."""
        while self.accepte:
            try:
                demande, expediteur = self.annonce.recvfrom(64)
                mot, _, code = demande.decode("ascii").partition(" ")
                if mot == "SUDOKU?" and self.code_valide(code):
                    self.annonce.sendto(f"SUDOKU! {code}".encode(), expediteur)
            except socket.timeout:
                pass
            except (OSError, UnicodeError):
                time.sleep(0.1)
        self.annonce.close()

    def _accepter(self):
        while self.accepte:
            try:
                connexion, _ = self.serveur.accept()
            except OSError:
                return
            threading.Thread(target=self._lire_invite, args=(connexion,), daemon=True).start()

    def _admettre(self, connexion, message):
        """Vérifie le code de l'invité ; renvoie son identifiant, ou None s'il est refusé."""
        with self.verrou:
            libres = [k for k in range(1, MAX_INVITES + 1) if k not in self.clients]
            if not isinstance(message, dict) or not self.code_valide(message.get("code")):
                _ecrire(connexion, {"type": "refus", "raison": "Code faux ou expiré : demande le code actuel à l'hôte."})
            elif not libres or not self.accepte:
                _ecrire(connexion, {"type": "refus", "raison": "La salle est pleine ou la partie a commencé."})
            else:
                identifiant = libres[0]
                _ecrire(connexion, {"type": "id", "id": identifiant})
                self.clients[identifiant] = connexion
                self.etat = "connecte"
                return identifiant
        return None

    def _lire_invite(self, connexion):
        lignes = _lignes(connexion)
        connexion.settimeout(5)  # le code doit arriver tout de suite
        identifiant = self._admettre(connexion, next(lignes, None))
        if identifiant is None:
            connexion.close()
            return
        connexion.settimeout(None)
        for m in lignes:
            if m.get("type") == "nom":
                self.noms[identifiant] = str(m.get("nom", "Joueur"))[:16]
                continue
            m["de"] = identifiant
            self.recus.put(m)
            self._relayer(m, sauf=identifiant)
        with self.verrou:
            self.clients.pop(identifiant, None)
            self.noms.pop(identifiant, None)
            if not self.clients:
                self.etat = "attente" if self.accepte else "ferme"
        self.recus.put({"type": "fin_connexion", "de": identifiant})
        self._relayer({"type": "abandon", "de": identifiant}, sauf=identifiant)

    def _relayer(self, message, sauf=None):
        for k, s in list(self.clients.items()):
            if k != sauf:
                _ecrire(s, message)

    def arreter_accepter(self):
        """La partie commence : plus personne ne peut entrer."""
        self.accepte = False
        try:
            self.serveur.close()
        except (OSError, AttributeError):
            pass

    # ----- invité -----
    def rejoindre(self, code):
        self.role, self.etat = "invite", "connexion"
        threading.Thread(target=self._connecter, args=(code.replace(" ", ""),), daemon=True).start()

    def _connecter(self, code):
        if not (len(code) == 6 and code.isascii() and code.isdigit()):
            self.erreur, self.etat = "Code invalide : il faut les 6 chiffres donnés par l'hôte.", "erreur"
            return
        erreur = ("Connexion impossible : vérifie le code, que vous êtes sur le même réseau "
                  f"et que le pare-feu laisse passer le port {PORT}.")
        adresse = chercher_hote(code)
        if not adresse:
            self.erreur, self.etat = "Partie introuvable : code faux ou expiré, autre réseau, ou pare-feu.", "erreur"
            return
        try:
            connexion = socket.create_connection((adresse, PORT), timeout=8)
            _ecrire(connexion, {"type": "code", "code": code})
            lignes = _lignes(connexion)
            reponse = next(lignes, None) or {}
            if reponse.get("type") != "id":
                connexion.close()
                self.erreur, self.etat = reponse.get("raison", erreur), "erreur"
                return
            connexion.settimeout(None)
        except OSError:
            self.erreur, self.etat = erreur, "erreur"
            return
        self.mon_id = reponse["id"]
        self.sock, self.etat = connexion, "connecte"
        threading.Thread(target=self._lire_hote, args=(lignes,), daemon=True).start()

    def _lire_hote(self, lignes):
        for m in lignes:
            self.recus.put(m)
        self.etat = "ferme"
        self.recus.put({"type": "fin_connexion", "de": 0})

    # ----- commun -----
    def envoyer(self, message):
        if self.role == "hote":
            self._relayer(dict(message, de=0))
        elif self.sock:
            _ecrire(self.sock, message)

    def recevoir(self):
        messages = []
        while True:
            try:
                messages.append(self.recus.get_nowait())
            except queue.Empty:
                return messages

    def fermer(self):
        self.accepte = False
        for s in [self.sock, self.serveur, *self.clients.values()]:
            for action in (lambda: s.shutdown(socket.SHUT_RDWR), lambda: s.close()):  # shutdown : l'autre côté est prévenu tout de suite
                try:
                    s and action()
                except OSError:
                    pass
