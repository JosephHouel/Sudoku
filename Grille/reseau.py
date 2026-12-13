"""Liaison réseau sur le même réseau local : un hôte (joueur 0) et jusqu'à 5 invités, en étoile.
L'hôte relaie à tous les autres les messages reçus ; chaque message porte l'identifiant « de » de son auteur."""
import json
import queue
import socket
import threading

PORT = 50555
MAX_INVITES = 5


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

    # ----- hôte -----
    def heberger(self):
        try:
            self.serveur = socket.socket()
            self.serveur.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.serveur.bind(("", PORT))
            self.serveur.listen(MAX_INVITES)
        except OSError as e:
            self.etat, self.erreur = "erreur", f"Impossible d'ouvrir le port {PORT} : {e}"
            return
        self.etat = "attente"
        threading.Thread(target=self._accepter, daemon=True).start()

    def _accepter(self):
        while self.accepte:
            try:
                connexion, _ = self.serveur.accept()
            except OSError:
                return
            with self.verrou:
                libres = [k for k in range(1, MAX_INVITES + 1) if k not in self.clients]
                if not libres or not self.accepte:
                    connexion.close()
                    continue
                identifiant = libres[0]
                self.clients[identifiant] = connexion
                self.etat = "connecte"
            _ecrire(connexion, {"type": "id", "id": identifiant})
            threading.Thread(target=self._lire_invite, args=(identifiant, connexion), daemon=True).start()

    def _lire_invite(self, identifiant, connexion):
        for m in _lignes(connexion):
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
    def rejoindre(self, adresse):
        self.role, self.etat = "invite", "connexion"
        threading.Thread(target=self._connecter, args=(adresse.strip(),), daemon=True).start()

    def _connecter(self, adresse):
        try:
            connexion = socket.create_connection((adresse, PORT), timeout=8)
            connexion.settimeout(None)
        except (OSError, UnicodeError):
            self.etat = "erreur"
            self.erreur = ("Connexion impossible : vérifie l'adresse, que l'hôte a bien créé la partie "
                           "(pas déjà 6 joueurs) et que le pare-feu laisse passer le port 50555.")
            return
        self.sock, self.etat = connexion, "connecte"
        threading.Thread(target=self._lire_hote, daemon=True).start()

    def _lire_hote(self):
        for m in _lignes(self.sock):
            if m.get("type") == "id":
                self.mon_id = m["id"]
            else:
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
