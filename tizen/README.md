# Installer l'appli sur une TV Samsung

L'appli **TV** est un lecteur IPTV (comptes Xtream Codes) qu'on pilote à la télécommande : direct avec le programme en
cours, films, séries avec reprise, recherche, favoris. Elle ne contient aucune chaîne ni aucun compte : chacun saisit
sur sa TV l'adresse, l'identifiant et le mot de passe de son propre abonnement, et ils restent sur la TV.

> **Avec Claude Code** : ouvre ce dossier dans Claude Code et dis « Installe l'appli sur ma TV Samsung ». Il suit ce
> guide, lance les commandes et te dit quoi faire sur la TV.

> **État** : testée dans un émulateur de TV Samsung 2020, pas encore sur une vraie TV. Si une étape coince, garde le
> message d'erreur exact.

## Ce qu'il faut

- Une TV Samsung de **2020 ou plus récente**. Les modèles plus anciens ont un navigateur trop ancien pour l'appli.
- Un ordinateur sur **le même réseau** que la TV (Wi-Fi ou câble). Mac ou Linux ; sous Windows, passer par Git Bash
  (pas encore essayé).
- Un **compte Samsung** (gratuit), pour le certificat qui autorise l'appli sur la TV.
- Environ 45 minutes la première fois, puis une minute par mise à jour.

## 1. Récupérer le projet

```
git clone https://github.com/CaY-1304/mric-tv-web.git
cd mric-tv-web
```

## 2. Passer la TV en mode développeur

1. Note l'adresse IP de l'**ordinateur** : sur Mac `ipconfig getifaddr en0` (ou Réglages Système → Wi-Fi →
   Détails), sur Windows `ipconfig`, sur Linux `hostname -I`.
2. Sur la TV, ouvre **Apps**, puis tape `1 2 3 4 5` avec les chiffres de la télécommande (ou le pavé qui s'affiche).
3. Dans la fenêtre **Developer mode** : mets **On**, saisis l'adresse IP de l'ordinateur, valide.
4. Éteins la TV **et débranche-la 30 secondes** : le mode développeur ne s'active qu'après un vrai redémarrage.
5. Note l'adresse IP de la **TV** : Paramètres → Général (ou Connexion) → Réseau → État du réseau → Paramètres IP.

## 3. Installer Tizen Studio (l'outil de Samsung)

1. Télécharge et installe **Tizen Studio** (la version avec l'interface, pas seulement la ligne de commande) en
   suivant le guide de Samsung : [Installing TV SDK](https://developer.samsung.com/smarttv/develop/getting-started/setting-up-sdk/installing-tv-sdk.html).
   Garde le dossier proposé (`~/tizen-studio` sur Mac et Linux, `C:\tizen-studio` sur Windows).
2. À la fin, le **Package Manager** s'ouvre. Onglet **Extension SDK** : installe **TV Extensions** et
   **Samsung Certificate Extension**. Prends la version la plus récente : depuis septembre 2025, celles d'avant la
   2.0.73 ne savent plus créer de certificat.

## 4. Brancher la TV à Tizen Studio et créer le certificat

1. Dans Tizen Studio : **Tools → Device Manager**, puis **Remote Device Manager** → **+** : un nom au choix,
   l'adresse IP de la TV, port `26101`. Passe **Connection** sur **On** : la TV apparaît dans la liste.
   Détails chez Samsung : [TV Device](https://developer.samsung.com/smarttv/develop/getting-started/using-sdk/tv-device.html).
2. **Tools → Certificate Manager** → **+** → **Samsung** → type **TV** → nom du profil : **`TV`** (exactement, le
   script d'installation le cherche sous ce nom).
3. Crée un certificat d'auteur (un nom et un mot de passe à retenir), puis connecte-toi avec ton compte Samsung.
   Pour le certificat de distributeur, la TV branchée à l'étape 1 est reprise d'office (son identifiant, le DUID).
   Détails chez Samsung : [Creating Certificates](https://developer.samsung.com/smarttv/develop/getting-started/setting-up-sdk/creating-certificates.html).

Le certificat ne vaut que pour les TV qu'il contient. Pour une autre TV : la brancher (étape 1), puis refaire un
certificat. Samsung conseille d'en garder une copie.

## 5. Installer l'appli

Depuis le dossier du projet, avec l'adresse IP de la TV :

```
bash tizen/installer.sh 192.168.1.50
```

Le script prépare l'appli, la signe avec le profil `TV`, l'installe et la lance. Elle s'appelle **TV** dans la liste
des applis de la TV.

- Tizen Studio installé ailleurs : `TIZEN_STUDIO=/chemin/vers/tizen-studio bash tizen/installer.sh 192.168.1.50`
- Sous Windows (Git Bash) : `TIZEN_STUDIO=/c/tizen-studio bash tizen/installer.sh 192.168.1.50`
- Profil de certificat nommé autrement : `TIZEN_PROFILE=MonProfil bash tizen/installer.sh 192.168.1.50`

## 6. Premier lancement

Sur la TV, appuie sur **OK** sur le champ *Serveur* pour ouvrir le clavier, saisis l'adresse de ton serveur Xtream,
puis l'identifiant et le mot de passe de ton abonnement, et **Se connecter**.

- **Partout** : flèches + OK. **Retour** ferme une fiche, remonte au menu, revient à l'Accueil, puis quitte l'appli
  (deux appuis).
- **Film / épisode** : OK met en pause, ← recule de 10 s, → avance de 30 s (garder appuyé pour cumuler), 1 à 9
  sautent à 10 %… 90 %. À la fin d'un épisode, « Continuer à regarder » : OK lance le suivant, Retour reste sur
  celui-ci.
- **Direct** : ↓ passe à la chaîne du dessous dans la liste, ↑ à celle du dessus ; P+ / P− comme sur la TV.

## Mettre à jour

```
git pull
bash tizen/installer.sh 192.168.1.50
```

## Si ça coince

- **« Tizen Studio introuvable »** : Tizen Studio n'est pas dans le dossier attendu ; lancer avec `TIZEN_STUDIO=…`
  (voir étape 5).
- **La connexion à la TV échoue** : vérifier que le mode développeur est sur **On** avec l'adresse IP de *cet*
  ordinateur, que la TV a été débranchée après, et que les deux sont sur le même réseau. L'adresse de l'ordinateur
  change parfois : la ressaisir dans la fenêtre Developer mode.
- **Erreur qui parle de certificat, de signature ou de profil** : le profil doit s'appeler `TV` (ou utiliser
  `TIZEN_PROFILE`), et le certificat doit avoir été créé pendant que *cette* TV était branchée (étape 4).
- **Une vidéo ne se lit pas** (« Lecture impossible sur cette TV ») : noter la chaîne ou le film et son format.

## Pour développer

Tout est dans `../index.html` : la même page sert la version web et la TV. Elle passe en mode télécommande toute
seule sur la TV, et la TV lit les flux avec son propre lecteur (AVPlay) : direct, MP4, MKV, AVI et son AC3 sans
conversion. Pas besoin du relais Vercel : l'appli parle directement au serveur Xtream.

- **Sur ordinateur** : ouvrir l'app avec `?tv=1` à la fin de l'adresse (flèches, Entrée, Échap). Les flux se lisent
  avec le lecteur du navigateur, pas celui de Samsung.
- **Sans compte** : `bash demo/preparer.sh && python3 demo/serveur.py` lance un faux serveur
  (`http://localhost:8788`, identifiant `demo`, mot de passe `demo`).
- **Sans le certificat** : `bash tizen/installer.sh` sans adresse IP prépare seulement `tizen/build/` et un paquet
  non signé `tizen/TV-emulateur.wgt`.

### Émulateur sur Mac

L'émulateur officiel de Samsung ne tourne pas sur les Mac à puce Apple. On utilise
[tvemu](https://github.com/jaimeneto85/tizen-tv-emulator-mac), un émulateur indépendant : il fait tourner l'appli dans
le même Chromium que la TV de l'année choisie, avec une télécommande à l'écran. Installation, une fois, dans son
dossier : `pnpm install --frozen-lockfile && pnpm run build`.

```
bash tizen/installer.sh                                   # fabrique tizen/TV-emulateur.wgt (non signé)
cd <dossier de tvemu>
pnpm tvemu engine install 69                              # une fois : Chromium des TV 2020 (le plus ancien supporté)
pnpm tvemu run <dossier du projet>/tizen/TV-emulateur.wgt --profile tizen-5.5
```

Il ne reproduit pas les décodeurs de la TV : le H.264 (donc la plupart des films), le MKV, l'AC3 et les flux en direct
ne s'y lisent pas, ce qui ne dit rien de la vraie TV. Pour tester la lecture, le faux serveur de `demo/` sert aussi la
mire en WebM : demander `…/series/demo/demo/<id>.webm`. L'émulateur ne gère pas non plus l'élément
`<object type="application/avplayer">` (case grise à la place de l'image) : l'appli le repère (`html.tvemu`) et y
affiche sa vidéo autrement. Rien de cela ne s'applique sur une vraie TV.

Testé le 2026-12-18 sur le profil TV 2020 (Chromium 69) avec le faux serveur : connexion, navigation, fiches, lecture
avec reprise, pause, avance et recul, épisode suivant, changement de chaîne, sortie par Retour.
