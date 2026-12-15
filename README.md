# IN200-Sudoku

Jeu commencé en groupe, à l'université.
Groupe de projet:
- Joseph HOUËL
- Adam CONTAT
- Louis THALGOTT-KAISER, responsable de la qualité du code
- Benjamin VRBANAC, responsable GitHub

Jeu finis en grande partie par moi même...


## Jeu en ligne sans toucher au pare-feu

Par défaut, le multijoueur marche en réseau local : l'hôte doit accepter des connexions entrantes, ce que le pare-feu
(ou un Wi-Fi qui bloque le broadcast) empêche souvent. Avec un **relais**, tout le monde se connecte *en sortant* : aucun port à ouvrir.

1. Lancer `relais.py` une fois sur une machine joignable par tous (VPS, Raspberry Pi, hébergeur acceptant le TCP brut) :
   `python relais.py 8443` (le port doit être ouvert **sur cette machine-là**, pas chez les joueurs).
2. Sur chaque PC qui joue, créer à la racine du projet un fichier `relais.txt` contenant `adresse.du.relais:8443`
   (ou définir la variable d'environnement `SUDOKU_RELAIS`).
3. Jouer comme d'habitude : créer une salle / entrer le code. Si le relais est injoignable ou ne connaît pas le code,
   le jeu essaie ensuite le réseau local.
