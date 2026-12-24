# Sources

Every move in `openings/` comes from one of the sources below, and every text marked
`origin: sourced` links to the exact page revision it paraphrases. Texts marked `origin: ai`
were written by an AI model to fill gaps in explanations. They have no source and are not
verified. The machine-readable version of this list is `sources/sources.yaml`; the validator
checks every citation against it.

Licences were checked on each source's own site on 2026-12-22.

## lichess-org/chess-openings

- **What:** a table of named openings (ECO code, name, moves).
- **Where:** <https://github.com/lichess-org/chess-openings>
- **Licence:** CC0 1.0 Universal (public domain dedication), from the repository's
  `COPYING.txt`. A copy is stored in `sources/lichess-chess-openings/COPYING.txt`.
- **Version used:** commit `48a8c0e733facfdc9a3723fe882e51ec28014074`, recorded in
  `sources/lichess-chess-openings/SOURCE.yaml`. The TSV files are stored unchanged, so
  positions can be named offline.
- **Used for:** move sources. A locator is `"<ECO> <exact name>"`, and that row must start
  with exactly the moves it covers (it may continue further).
- **Re-import:** `make content-tool ARGS="import-lichess-openings --commit <sha>"`.

## Wikibooks: Chess Opening Theory

- **What:** a collaboratively written book with one page per opening position.
- **Where:** <https://en.wikibooks.org/wiki/Chess_Opening_Theory>
- **Licence:** text under Creative Commons Attribution-ShareAlike 4.0
  (<https://creativecommons.org/licenses/by-sa/4.0/>), as stated by the site's licence
  information (MediaWiki `siteinfo` API, `rightsinfo`).
- **Used for:** move sources (the moves in a page title) and explanations. Explanations are
  paraphrased in original words, and only where the page supports the whole claim.
- **Citations:** each sourced text stores a permanent link to the revision it was based on
  (`index.php?title=...&oldid=...`) and the retrieval date. The authors of each revision are
  listed in that page's history on Wikibooks.

## Lichess Opening Explorer (tool only)

- **What:** how often moves were played, from Lichess games and a masters database.
- **Where:** <https://lichess.org/analysis#explorer> (API `https://explorer.lichess.ovh`)
- **Licence:** Lichess publishes its game database under CC0
  (<https://database.lichess.org/>); broadcast games are CC BY-SA 4.0.
- **Used for:** only to help an author choose realistic side lines. Popularity numbers are
  never written into content.
- **Token:** `tools/content` reads `LICHESS_TOKEN` from the environment (put it in `.env`).
  When checked on 2026-12-22, the masters endpoint answered without a token, while the
  player-games endpoint required one (HTTP 401). The tool asks for a token for both, so
  there is one simple rule.
- **Status:** not used for `italian-game-white`, because no token was configured. Its side
  lines were chosen from the other two sources.
  Not used for `italian-game-black` or `queens-gambit-declined-black` either: their lines
  were chosen from the opening table and the Wikibooks page tree.

## Engine

Stockfish (Debian package, GPL-3.0) evaluates every line; see `reports/engine/`. Engine
results support tactical claims only. They do not prove a strategic explanation.

**Engine moves (source id `stockfish`).** When a line ends on the opponent's move and no
reference source lists the trained side's answer, the line may end with **one** extra move:
Stockfish's best move at the content-check settings (one thread, fixed nodes, cleared hash,
so the result repeats). It is marked as an engine choice in the app, never presented as
theory, and `make engine-check` flags it if it is no longer the engine's best move. Engine
output is not a creative work, so it adds no licence terms.
