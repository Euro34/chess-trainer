# Puzzles (planned)

Not built yet. The frontend shows a "Coming soon" page at `/puzzles`.

When it is built, it should reuse `app/chess_core` for positions and move judging, the
progress module for attempts and review scheduling (`item_type = "puzzle"`), and the shared
board on the frontend. It must not import the openings module's internals.
