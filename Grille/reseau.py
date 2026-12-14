"""Liaison réseau sur le même réseau local : un hôte (joueur 0) et jusqu'à 5 invités, en étoile.
L'hôte relaie à tous les autres les messages reçus ; chaque message porte l'identifiant « de » de son auteur."""
import json
import queue
import socket
import threading
import time

PORT = 50555
MAX_INVITES = 5
DUREE_CODE = 10 * 60  # durée de validité d'un code, en secondes

# Brouillage du code : multiplication modulo un million, réversible car MULTIPLICATEUR est premier avec 10**6
MULTIPLICATEUR, DECALAGE = 741_457, 283_919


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


def creer_code(ip, instant=None):
    """Code à 6 chiffres : la fin de l'adresse IP et un numéro de période, brouillés ensemble."""
    _, _, c, d = (int(x) for x in ip.split("."))
    periode = int((time.time() if instant is None else instant) // DUREE_CODE) % 15
    valeur = periode * 65536 + c * 256 + d
    return f"{(valeur * MULTIPLICATEUR + DECALAGE) % 10**6:06d}"


def adresse_du_code(code, mon_ip):
    """Retrouve l'adresse de l'hôte : début de notre propre adresse + fin contenue dans le code."""
    valeur = (int(code) - DECALAGE) * pow(MULTIPLICATEUR, -1, 10**6) % 10**6
    if valeur >= 15 * 65536:
        return None
    c, d = divmod(valeur % 65536, 256)
    a, b = mon_ip.split(".")[:2]
    return f"{a}.{b}.{c}.{d}"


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

    # ----- hôte -----
    def nouveau_code(self):
        maintenant = time.time()
        self.code, self.expiration = creer_code(ip_locale(), maintenant), maintenant + DUREE_CODE

    def code_valide(self, code):
        return code == self.code and time.time() < self.expiration

    def heberger(self):
        try:
            self.serveur = socket.socket()
            self.serveur.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.serveur.bind(("", PORT))
            self.serveur.listen(MAX_INVITES)
        except OSError as e:
            self.etat, self.erreur = "erreur", f"Impossible d'ouvrir le port {PORT} : {e}"
            return
        self.nouveau_code()
        self.etat = "attente"
        threading.Thread(target=self._accepter, daemon=True).start()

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
        adresse = None
        if len(code) == 6 and code.isascii() and code.isdigit():
            adresse = adresse_du_code(code, ip_locale())
        if not adresse:
            self.erreur, self.etat = "Code invalide : il faut les 6 chiffres donnés par l'hôte.", "erreur"
            return
        erreur = ("Connexion impossible : vérifie le code, que vous êtes sur le même réseau "
                  f"et que le pare-feu laisse passer le port {PORT}.")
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
