# Tactics (planned)

Not built yet. The frontend shows a "Coming soon" page at `/tactics`.

When it is built, it should reuse `app/chess_core` for positions and move judging, the
progress module for attempts and review scheduling (`item_type = "tactic"`), and the shared
board on the frontend. It must not import the openings module's internals.
