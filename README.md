# TV — lecteur IPTV pour ordinateur, téléphone et TV Samsung

**TV Samsung : le guide d'installation est dans [`tizen/README.md`](tizen/README.md).** Avec Claude Code, il suffit
d'ouvrir ce dossier et de dire « Installe l'appli sur ma TV Samsung ».

## Version web

La même app que sur la TV, en un seul fichier (`index.html`) : ordinateur et téléphone.
Elle parle directement à ton serveur Xtream ; tes identifiants restent dans le navigateur de l'appareil.

    bash servir.sh        # affiche l'adresse à ouvrir sur le Mac et sur le téléphone (même Wi-Fi)

Sur iPhone : ouvre l'adresse dans Safari → Partager → « Sur l'écran d'accueil » pour l'avoir comme une app.

Direct (catégories, programme en cours, favoris, zapping), Films, Séries (reprise, « Continuer à regarder »
à la fin d'un épisode), Recherche dans tout le catalogue (gardé dans le navigateur après le 1er chargement).

## Version hébergée (Vercel) et relais
Une page en HTTPS ne peut pas lire un flux servi en HTTP simple : le navigateur le bloque. Quand la lecture directe
échoue, l'app repasse par `/api/relay` (`api/relay.js`), qui va chercher le flux et le ressert en HTTPS. Dans ce cas
l'adresse du flux (identifiants compris) et la vidéo traversent la fonction Vercel ; rien n'y est enregistré.
Le relais se règle par deux variables Vercel, jamais dans le code : `RELAY_HOSTS` (serveurs autorisés, séparés par
des virgules, à mettre à jour si le fournisseur change d'adresse) et `RELAY_SECRET` (clé de signature, 32 caractères
ou plus). Sans elles, le relais refuse tout. En local (`servir.sh`), l'app parle toujours directement au serveur.

## Films en MKV
Les navigateurs ne lisent pas le MKV (Safari) ou sans le son AC3/DTS (Chrome). L'app le convertit donc à la volée,
dans la page : l'image est recopiée telle quelle, le son aussi quand le navigateur sait le lire, sinon il est
réencodé en AAC. La bibliothèque (Mediabunny) n'est chargée que lorsqu'un MKV est lancé. La piste son française
est choisie quand elle existe. Sur iPhone il faut iOS 17.1 ou plus récent. Pas d'AirPlay ni de sous-titres pour ces films.

Limites d'un navigateur : les AVI, et les MKV dont l'image n'est pas décodable par l'appareil, ne se lisent pas ;
l'app propose alors « Ouvrir dans VLC » ou de copier le lien. Pas de guide des programmes dans cette version.

## TV Samsung
La même page tourne en appli sur les TV Samsung (Tizen), à la télécommande, avec le lecteur de la TV : voir
[`tizen/README.md`](tizen/README.md). Pour essayer le mode télécommande sur ordinateur, ajouter `?tv=1` à l'adresse.

## Tester sans compte
    bash demo/preparer.sh && python3 demo/serveur.py     # faux serveur : http://localhost:8788, demo / demo
