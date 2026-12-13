import os

# les sauvegardes et images sont trouvées quel que soit le dossier de lancement
os.chdir(os.path.dirname(os.path.abspath(__file__)))

from GUI.fenetre import racine
from GUI import profils
from GUI.menu import aller_menu

if __name__ == "__main__":
    profils.appliquer(profils.actuel())
    aller_menu()
    racine.mainloop()
