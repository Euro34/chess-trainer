# Content licence

This licence covers the `content/` folder only. The program code is licensed under
GPL-3.0-or-later (see `../LICENSE`).

## Summary

| Part | Licence |
|---|---|
| `sources/lichess-chess-openings/` (opening-name tables) | CC0 1.0 (public domain dedication), unchanged from upstream |
| `openings/` (courses and lines) | CC BY-SA 4.0 |
| `reports/` (engine reports) | CC BY-SA 4.0 |
| `sources/sources.yaml`, `SOURCES.md`, this file | CC BY-SA 4.0 |

## Why CC BY-SA 4.0

Many explanations in `openings/` paraphrase text from Wikibooks "Chess Opening Theory", which
is licensed under CC BY-SA 4.0. A close paraphrase may count as an adaptation, and adaptations
must use the same licence. So the course files are released under CC BY-SA 4.0 as a whole.
This also covers the AI-written texts and the move lists mixed in with them. Licensing a
single file in pieces would be confusing and easy to get wrong.

## Attribution

- Explanations marked `origin: sourced` with `source_id: wikibooks-chess-opening-theory` are
  adapted from Wikibooks, "Chess Opening Theory", by Wikibooks contributors, CC BY-SA 4.0.
  Each such text links to the exact page revision it was based on, whose history lists the
  authors. Changes: rewritten in original words and shortened.
- Opening names and move orders come from lichess-org/chess-openings (CC0), commit
  `48a8c0e733facfdc9a3723fe882e51ec28014074`.
- Texts marked `origin: ai` were written by an AI model for this project.

The full licence text is at <https://creativecommons.org/licenses/by-sa/4.0/legalcode>.
