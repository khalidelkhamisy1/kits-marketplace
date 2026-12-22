# Source of this folder

- Repository: https://github.com/mattpocock/skills
- Commit: `6634aff3416b6cd9cc6ac825ab68349096ff35eb` (2026-12-19, v1.3.2)
- Licence: MIT, (c) 2026 Matt Pocock, see `LICENSE`
- Copied: `skills/engineering` (61 files), `skills/productivity` (19), the engineering guide pages (21), `LICENSE`: 102 files
- Written by this kit, not by the author: this file and `MANIFEST.json`

Nothing here is edited. `scripts/vendor_check.py` compares every file with `MANIFEST.json`.

## Updating
1. Export the new commit with `git archive` and `-c core.autocrlf=false`, so line endings stay as published.
2. Read the whole diff. These files are instructions an agent will follow.
3. Run `vendor_check.py --write`, change the commit above, rebuild the plugin and run `vendor_check.py --plugin <built plugin>`.
