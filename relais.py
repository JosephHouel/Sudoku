"""Relais du jeu en ligne : à lancer une seule fois sur une machine joignable par tous (VPS, Raspberry Pi, hébergeur...).

Les joueurs s'y connectent en SORTANT : personne n'a besoin d'ouvrir un port ni de toucher à son pare-feu.
Le relais ne comprend rien au jeu : il met en relation un hôte et un invité qui donnent le même code,
puis recopie les octets de l'un vers l'autre.

    python relais.py            # écoute sur le port 50556 (ou la variable d'environnement PORT)
    python relais.py 8443       # ou sur le port de ton choix
"""
import json
import os
import select
import socket
import sys
import threading

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get("PORT", 50556))
MAX_FENTES_PAR_CODE = 8
MAX_FENTES = 2000

attente = {}  # code -> sockets d'hôtes en attente d'un invité
verrou = threading.Lock()


def lire_ligne(s, limite=256):
    """Lit la première ligne octet par octet, pour ne rien consommer de ce qui suit."""
    donnees = b""
    while not donnees.endswith(b"\n") and len(donnees) < limite:
        octet = s.recv(1)
        if not octet:
            raise OSError("fermé")
        donnees += octet
    return json.loads(donnees.decode("utf-8"))


def vivant(s):
    """Une fente en attente n'envoie rien : si elle est « lisible », c'est qu'elle est fermée."""
    try:
        if select.select([s], [], [], 0)[0]:
            return False
        return True
    except (OSError, ValueError):
        return False


def fermer(s):
    for action in (lambda: s.shutdown(socket.SHUT_RDWR), lambda: s.close()):
        try:
            action()
        except OSError:
            pass


def copier(source, destination):
    try:
        while True:
            morceau = source.recv(65536)
            if not morceau:
                break
            destination.sendall(morceau)
    except OSError:
        pass
    fermer(source)
    fermer(destination)


def prendre_hote(code):
    with verrou:
        liste = attente.get(code, [])
        while liste:
            hote = liste.pop(0)
            if vivant(hote):
                if not liste:
                    attente.pop(code, None)
                return hote
            fermer(hote)
        attente.pop(code, None)
    return None


def ajouter_hote(code, s):
    with verrou:
        liste = [h for h in attente.get(code, []) if vivant(h)]
        total = sum(len(v) for v in attente.values())
        if len(liste) >= MAX_FENTES_PAR_CODE or total >= MAX_FENTES:
            fermer(s)
            return
        liste.append(s)
        attente[code] = liste


def traiter(s):
    try:
        s.settimeout(10)
        m = lire_ligne(s)
        code = m.get("code")
        if m.get("type") != "relais" or not (isinstance(code, str) and code.isdigit() and len(code) == 6):
            return fermer(s)
        s.settimeout(None)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        if m.get("role") == "hote":
            return ajouter_hote(code, s)
        hote = prendre_hote(code)
        if hote is None:
            s.sendall(b'{"type": "absent"}\n')
            return fermer(s)
        s.sendall(b'{"type": "ok"}\n')
        threading.Thread(target=copier, args=(hote, s), daemon=True).start()
        copier(s, hote)
    except (OSError, ValueError, AttributeError):
        fermer(s)


def main():
    serveur = socket.socket()
    serveur.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    serveur.bind(("", PORT))
    serveur.listen(100)
    print(f"Relais Sudoku en écoute sur le port {PORT}")
    while True:
        connexion, _ = serveur.accept()
        threading.Thread(target=traiter, args=(connexion,), daemon=True).start()


if __name__ == "__main__":
    main()
