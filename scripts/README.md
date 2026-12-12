# Profile tiles

`build_bento.py` generates every tile in `assets/bento/`. Each tile is a self-contained, animated SVG: icons and screenshots are embedded, so GitHub never loads anything from another site. Viewers who have turned on reduced motion see still tiles.

```bash
pip install pillow
python3 scripts/build_bento.py
```

## Sources

- `sources/apps/*.png`: app icons (256 px, from each app's App Store listing)
- `sources/shots/*.jpg`: one App Store screenshot per app (460 px wide)
- `sources/simple-icons.json`: logo paths and brand colors for the stack tile, taken from [Simple Icons](https://simpleicons.org) (CC0)

## Adding a new app

1. Save its icon as `sources/apps/<slug>.png` and a screenshot as `sources/shots/<slug>.jpg`.
2. Add an entry to `APPS` in `build_bento.py`, with its name, kind, two glow colors, one-line description and stack.
3. Run the script, then add a row to `README.md`. Tiles go in pairs at `width="49%"`, each wrapped in a link.
4. Update the "5 live products" count in `now()` and the hero chips if needed.

Open-source projects work the same way through `OSS`. The stack tile reads `GROUPS`, and any new logo must be added to `sources/simple-icons.json` first.
