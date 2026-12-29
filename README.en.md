# twellie-rapide

Patches a [Twellie](https://github.com/nkatchik/smarttv-twitch) (lightweight Twitch client for Samsung Tizen TVs) `.wgt` package: `147 KB → 106 KB`. [Version française](README.md)

## What `tools/fabriquer.py` changes

- **Fixes upstream duplicate script in `index.html`:** `core/scenes/channel-page-scene.js` was loaded and executed twice on every launch.
- **Faster live stream startup:** configures AVPlay buffers (`PLAYER_BUFFER_FOR_PLAY = 1 s`, `PLAYER_BUFFER_FOR_RESUME = 2 s`) in `platform/player.js`.
- **Less startup parsing:** drops 10 unused `lang/*.js` files (`en` + `fr` kept), 8 unused web favicons, and `-53 KB` of JS comments (every file verified with `node --check`).
- **Defaults & CSS:** French UI and `pageSize = 20` (down from 30) by default, with `transition` and `box-shadow` stripped directly in `ui/styles.css`.

## Usage

**Download:** [latest release](https://github.com/glime32/twellie-rapide/releases/latest), ready to use.

```sh
python3 tools/fabriquer.py Twellie.wgt -o construit/Twellie-opti.wgt
python3 tools/essais.py construit/Twellie-opti.wgt
aerotizen --tv 192.168.1.X install construit/Twellie-opti.wgt
```

The full set of TV optimization scripts lives in [tele-samsung-opti](https://github.com/glime32/tele-samsung-opti). MIT for these scripts; Twellie is not redistributed here.
