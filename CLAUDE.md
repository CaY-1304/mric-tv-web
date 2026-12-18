# TV — notes pour Claude Code

Lecteur IPTV (comptes Xtream Codes) en une seule page, `index.html`, pour ordinateur et téléphone, aussi empaqueté
en appli pour TV Samsung (dossier `tizen/`). Le dépôt ne contient aucun compte : chacun saisit ses identifiants sur
son appareil.

## « Installe l'appli sur ma TV Samsung »

Suivre `tizen/README.md` dans l'ordre, une étape à la fois, et vérifier chacune avant de passer à la suivante.

**À faire par la personne**, en lui disant exactement quoi faire :
- tout ce qui se passe sur la TV : mode développeur, redémarrage, lecture de l'adresse IP de la TV ;
- l'installation de Tizen Studio s'il manque (installeur graphique) et des deux extensions du Package Manager ;
- la création du certificat dans le Certificate Manager, avec son compte Samsung. Ne jamais demander ni saisir le
  mot de passe du compte Samsung ou du certificat.

**À faire par Claude** :
- regarder ce qui est déjà en place : `ls ~/tizen-studio/tools/ide/bin/tizen ~/tizen-studio/tools/sdb`, puis
  `~/tizen-studio/tools/ide/bin/tizen security-profiles list` (il faut un profil nommé `TV`) ;
- donner l'adresse IP de l'ordinateur à saisir dans le mode développeur de la TV (`ipconfig getifaddr en0` sur Mac) ;
- vérifier la connexion : `~/tizen-studio/tools/sdb connect <IP de la TV>` puis `~/tizen-studio/tools/sdb devices`
  (la TV doit apparaître) ;
- installer : `bash tizen/installer.sh <IP de la TV>`, lire la sortie, et en cas d'erreur suivre « Si ça coince »
  dans `tizen/README.md`.

Ne jamais écrire dans le dépôt d'identifiants IPTV, d'adresse de serveur, de certificat ni de mot de passe.

## Développer

- Tout est dans `index.html`. Le mode TV s'active avec `window.tizen` (sur la TV) ou `?tv=1` (sur ordinateur). Sur
  la TV, la vidéo passe par le lecteur de Samsung : adaptateur `avVideo()`.
- `tizen/installer.sh` fabrique l'appli TV à partir de `index.html` : ne pas modifier la page dans `tizen/build/`.
- Garder la page lisible par les TV de 2020 (Chromium 69) : pas de `??`, `?.` ni `inset:`. Vérifier dans
  l'émulateur tvemu (voir `tizen/README.md`).
- Tester sans compte : `bash demo/preparer.sh && python3 demo/serveur.py` (faux serveur sur `http://localhost:8788`,
  identifiant et mot de passe `demo`), puis `python3 -m http.server 8790` et ouvrir `http://localhost:8790/?tv=1`.
- Ne jamais afficher ni enregistrer l'adresse d'un flux réel : elle contient l'identifiant et le mot de passe.
