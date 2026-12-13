"""Copie dans le presse-papiers du système : le texte reste collable ailleurs, même jeu fermé."""
import subprocess
import sys


def copier(widget, texte: str) -> bool:
    """Renvoie True si le texte se trouve bien dans le presse-papiers."""
    widget.clipboard_clear()
    widget.clipboard_append(texte)
    widget.update()  # sans cela, Tk peut ne jamais transmettre le texte au système
    if sys.platform == "win32":
        commandes = [["clip"]]
    elif sys.platform == "darwin":
        commandes = [["pbcopy"]]
    else:
        commandes = [["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"]]
    for commande in commandes:
        try:
            subprocess.run(commande, input=texte.encode("ascii", "ignore"), check=True, timeout=2,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            return True
        except (OSError, subprocess.SubprocessError):
            pass  # outil absent : on essaie le suivant
    try:
        return widget.clipboard_get() == texte
    except Exception:
        return False
