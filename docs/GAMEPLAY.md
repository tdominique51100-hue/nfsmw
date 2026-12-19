# Jouabilité : NFS Most Wanted sur Batocera

## Ce qu'on peut changer et ce qu'on ne peut pas

Une « refonte du gameplay » au sens propre (nouvelle physique, nouvelle IA de police, nouvelles
missions) voudrait dire réécrire le code du jeu : ce n'est pas faisable proprement sur la version PS2.
Ce qui est faisable :

1. **Les commandes** : manette, gâchettes analogiques, volant. C'est le plus gros gain de confort.
2. **La fluidité** : rendu stable, synchronisation verticale, overclock de l'EE émulé.
3. **Des valeurs de jeu**, via des patches `.pnach` : argent, niveau de recherche, nitro, ralenti.

## 1. Commandes

- **Gâchettes analogiques** : dans les options du jeu, menu *Commandes*, mets l'accélération sur R2
  et le frein sur L2. PCSX2 transmet la pression des gâchettes : tu doses l'accélérateur
  au lieu de jouer en tout-ou-rien.
- **Zone morte du stick** : si la direction est trop nerveuse, règle-la dans les réglages manette de
  Batocera, ou dans la configuration des manettes de PCSX2.
- **Volant** : le profil Batocera de PCSX2 accepte les volants (options `use_wheels`,
  `wheel_rotation`, `wheel_deadzone`, `pcsx2_wheel_type`). Choisis *Driving Force Pro* pour un
  volant 900°, puis règle la rotation sur 270 à 360° pour garder une direction vive.

## 2. Fluidité

Le profil active déjà la synchronisation verticale et le préchargement des textures. Si la
fréquence d'images chute pendant les grosses poursuites :

```
ps2["<ton ISO>"].pcsx2_eecyclerate=1     # EE à 130 %
```

À tester en jeu, puis à retirer si des bugs apparaissent : physique bizarre, son décalé.
Un patch **60 FPS** n'est utilisable que s'il existe dans la base de patches intégrée à PCSX2 pour
**ta** version du jeu. Je n'ai pas pu le vérifier, donc le profil ne l'active pas.

## 3. Remplir le modèle `.pnach`

Le fichier `cheats/nfsmw-gameplay.pnach.template` contient la structure, mais aucune adresse.
Les adresses dépendent de la version du jeu, et des valeurs inventées planteraient le jeu
ou abîmeraient ta sauvegarde.

Méthode (avec l'interface de PCSX2 ou l'outil de recherche mémoire de ton choix) :

1. Commence une course et note une valeur visible, par exemple ton argent : 12 500.
2. Recherche cette valeur (32 bits, décimal) dans la mémoire EE.
3. Fais changer la valeur en jeu (achète une pièce), puis filtre sur la nouvelle valeur.
   Répète jusqu'à ce qu'il reste 1 à 3 adresses.
4. Pour les jauges (nitro, ralenti), qui n'ont pas de chiffre à l'écran, cherche « valeur inconnue »,
   puis filtre par « a diminué » ou « a augmenté » selon l'état de la jauge.
5. Recopie l'adresse dans la ligne `patch=1,EE,<adresse>,word,<valeur>` du bloc voulu,
   et retire le `//` en début de ligne.
6. **Sauvegarde ta carte mémoire avant de tester.**

Installation :

```bash
cp cheats/nfsmw-gameplay.pnach.template cheats/nfsmw-gameplay.pnach   # puis édite
batocera/install_batocera.sh cheats cheats/nfsmw-gameplay.pnach SLES-53857 <CRC>
```

Le CRC du jeu figure dans le journal de PCSX2 au lancement (`/userdata/system/logs/`).
