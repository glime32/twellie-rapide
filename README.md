# twellie-rapide

Patche un paquet `.wgt` de [Twellie](https://github.com/nkatchik/smarttv-twitch) (client Twitch léger pour télé Samsung Tizen) : `147 Ko → 106 Ko`. [English version](README.en.md)

## Ce que change `tools/fabriquer.py`

- **Corrige le doublon amont dans `index.html` :** `core/scenes/channel-page-scene.js` était chargé et exécuté deux fois à chaque démarrage.
- **Démarrage plus rapide des directs :** règle les tampons AVPlay (`PLAYER_BUFFER_FOR_PLAY = 1 s`, `PLAYER_BUFFER_FOR_RESUME = 2 s`) dans `platform/player.js`.
- **Moins de scripts et fichiers au lancement :** retire 10 fichiers `lang/*.js` inutilisés (`en` + `fr` gardées), 8 favicons web inutiles et `-53 Ko` de commentaires JS (chaque fichier vérifié par `node --check`).
- **Réglages et CSS :** français et grille `pageSize = 20` (au lieu de 30) par défaut, `transition` et `box-shadow` retirées directement dans `ui/styles.css`.

## Utilisation

**Télécharger :** [dernière version](https://github.com/glime32/twellie-rapide/releases/latest), prêt à servir.

```sh
python3 tools/fabriquer.py Twellie.wgt -o construit/Twellie-opti.wgt
python3 tools/essais.py construit/Twellie-opti.wgt
aerotizen --tv 192.168.1.X install construit/Twellie-opti.wgt
```

L'ensemble des scripts pour toute la télé est regroupé dans [tele-samsung-opti](https://github.com/glime32/tele-samsung-opti). MIT pour ces scripts ; Twellie n'est pas redistribué ici.
