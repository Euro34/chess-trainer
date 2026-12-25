# Engine check: traps

Engine: Stockfish 17.1, 2,000,000 nodes per search, 1 thread, 16 MB hash, cleared between searches.
Generated: 2026-12-25T12:24:27+00:00. Threshold: 80 cp.
Scores are centipawns from the mover's point of view.

**352 moves checked, 0 flagged for review.**

| Line | Ply | Kind | Move | Engine best | Best | Move | Loss | Depth | Flag |
|---|---|---|---|---|---|---|---|---|---|
| bishops-opening-queen-f3 | 6 | trap_move | Nf6 | Nf6 | +14 | +22 | 0 | 25 |  |
| bishops-opening-queen-f3 | 7 | trap_answer | Ne2 | Ne2 | -22 | -12 | 0 | 24 |  |
| bishops-opening-queen-f3 | 7 | trap_fall | g4 | Ne2 | -22 | -385 | 363 | 24 |  |
| bishops-opening-queen-f3 | 8 | refutation | Nd4 | Nd4 | +360 | +385 | 0 | 24 |  |
| bishops-opening-queen-f3 | 7 | trap_fall | Nh3 | Ne2 | -22 | -341 | 319 | 23 |  |
| bishops-opening-queen-f3 | 8 | refutation | Nd4 | Nd4 | +293 | +313 | 0 | 23 |  |
| bishops-opening-queen-f3 | 10 | refutation | d5 | d5 | +375 | +300 | 75 | 24 |  |
| blackburne-shilling-gambit | 6 | trap_move | Nd4 | Bc5 | -16 | -132 | 116 | 25 |  |
| blackburne-shilling-gambit | 7 | trap_answer | Nxd4 | Nxd4 | +132 | +124 | 8 | 26 |  |
| blackburne-shilling-gambit | 7 | trap_fall | Nxe5 | Nxd4 | +132 | -63 | 195 | 26 |  |
| blackburne-shilling-gambit | 8 | refutation | Qg5 | Qg5 | +58 | +58 | 0 | 24 |  |
| blackburne-shilling-gambit | 10 | refutation | Qxg2 | Qxg2 | +529 | +529 | 0 | 22 |  |
| blackburne-shilling-gambit | 12 | refutation | Qxe4+ | Qxe4+ | +580 | +565 | 15 | 20 |  |
| blackburne-shilling-gambit | 14 | refutation | Nf3# | Nf3# | mate 1 | mate 1 | 0 | 245 |  |
| blackburne-shilling-gambit | 7 | trap_fall | Ng5 | Nxd4 | +132 | -464 | 596 | 24 |  |
| blackburne-shilling-gambit | 8 | refutation | Qxg5 | Qxg5 | +492 | +492 | 0 | 22 |  |
| busch-gass-qh4 | 6 | trap_move | Qh4 | Nc6 | -160 | -273 | 113 | 23 |  |
| busch-gass-qh4 | 7 | trap_answer | d4 | d4 | +262 | +259 | 3 | 24 |  |
| busch-gass-qh4 | 7 | trap_fall | g3 | d4 | +262 | -273 | 535 | 24 |  |
| busch-gass-qh4 | 8 | refutation | Qxe4+ | Qxe4+ | +303 | +285 | 18 | 22 |  |
| busch-gass-qh4 | 7 | trap_fall | Nd3 | d4 | +262 | +50 | 212 | 24 |  |
| busch-gass-qh4 | 8 | refutation | Qxe4+ | Qxe4+ | -49 | -46 | 0 | 25 |  |
| busch-gass-qh4 | 7 | trap_fall | Nf3 | d4 | +262 | mate -1 | 100261 | 24 |  |
| busch-gass-qh4 | 8 | refutation | Qxf2# | Qxf2# | mate 1 | mate 1 | 0 | 245 |  |
| caro-kann-advance-h4 | 7 | trap_move | h4 | Nf3 | +43 | +36 | 7 | 24 |  |
| caro-kann-advance-h4 | 8 | trap_answer | h5 | h5 | -38 | -25 | 0 | 26 |  |
| caro-kann-advance-h4 | 8 | trap_fall | e6 | h5 | -38 | -330 | 292 | 22 |  |
| caro-kann-advance-h4 | 9 | refutation | g4 | g4 | +327 | +336 | 0 | 22 |  |
| caro-kann-advance-h4 | 11 | refutation | f3 | f3 | +324 | +325 | 0 | 24 |  |
| caro-kann-advance-h4 | 13 | refutation | h5 | h5 | +350 | +353 | 0 | 24 |  |
| caro-kann-fantasy-e5 | 8 | trap_move | e5 | e5 | -51 | -47 | 0 | 23 |  |
| caro-kann-fantasy-e5 | 9 | trap_answer | Nf3 | Nf3 | +40 | +52 | 0 | 24 |  |
| caro-kann-fantasy-e5 | 9 | trap_fall | c3 | Nf3 | +40 | -174 | 214 | 24 |  |
| caro-kann-fantasy-e5 | 10 | refutation | Qh4+ | Qh4+ | +179 | +179 | 0 | 25 |  |
| caro-kann-fantasy-e5 | 9 | trap_fall | d5 | Nf3 | +40 | -400 | 440 | 24 |  |
| caro-kann-fantasy-e5 | 10 | refutation | Qh4+ | Qh4+ | +400 | +418 | 0 | 26 |  |
| caro-kann-smothered-mate | 9 | trap_move | Qe2 | Nf3 | +31 | +35 | 0 | 26 |  |
| caro-kann-smothered-mate | 10 | trap_answer | Ndf6 | Ndf6 | -28 | -27 | 0 | 28 |  |
| caro-kann-smothered-mate | 10 | trap_fall | Ngf6 | Ndf6 | -28 | mate -1 | 99971 | 28 |  |
| caro-kann-smothered-mate | 11 | refutation | Nd6# | Nd6# | mate 1 | mate 1 | 0 | 245 |  |
| dutch-hopton-attack-e3 | 7 | trap_move | e3 | e3 | +65 | +58 | 7 | 24 |  |
| dutch-hopton-attack-e3 | 8 | trap_answer | Bg7 | Bg7 | -61 | -62 | 1 | 24 |  |
| dutch-hopton-attack-e3 | 8 | trap_fall | gxh4 | Bg7 | -61 | mate -1 | 99938 | 24 |  |
| dutch-hopton-attack-e3 | 9 | refutation | Qh5# | Qh5# | mate 1 | mate 1 | 0 | 245 |  |
| elephant-trap | 10 | trap_move | exd5 | exd5 | -33 | -30 | 0 | 28 |  |
| elephant-trap | 11 | trap_answer | e3 | e3 | +31 | +32 | 0 | 27 |  |
| elephant-trap | 11 | trap_fall | Nxd5 | e3 | +31 | -419 | 450 | 21 |  |
| elephant-trap | 12 | refutation | Nxd5 | Nxd5 | +420 | +414 | 6 | 22 |  |
| elephant-trap | 14 | refutation | Bb4+ | Bb4+ | +413 | +413 | 0 | 24 |  |
| elephant-trap | 16 | refutation | Kxd8 | Kxd8 | +402 | +418 | 0 | 22 |  |
| english-e4-push | 4 | trap_move | e4 | e4 | -4 | +10 | 0 | 25 |  |
| english-e4-push | 5 | trap_answer | Nd4 | Nd4 | +6 | -5 | 11 | 25 |  |
| english-e4-push | 5 | trap_fall | Ne5 | Nd4 | +6 | -276 | 282 | 23 |  |
| english-e4-push | 6 | refutation | d6 | d6 | +285 | +312 | 0 | 23 |  |
| english-e4-push | 5 | trap_fall | Ng5 | Nd4 | +6 | -378 | 384 | 24 |  |
| english-e4-push | 6 | refutation | Qxg5 | Qxg5 | +391 | +399 | 0 | 25 |  |
| englund-gambit-qb4 | 8 | trap_move | Qb4+ | d6 | -163 | -160 | 0 | 26 |  |
| englund-gambit-qb4 | 9 | trap_answer | Bd2 | Bd2 | +165 | +159 | 6 | 25 |  |
| englund-gambit-qb4 | 9 | trap_fall | c3 | Bd2 | +165 | -356 | 521 | 21 |  |
| englund-gambit-qb4 | 10 | refutation | Qxf4 | Qxf4 | +386 | +377 | 9 | 23 |  |
| englund-gambit-qb4 | 9 | trap_fall | Qd2 | Bd2 | +165 | -379 | 544 | 21 |  |
| englund-gambit-qb4 | 10 | refutation | Qxb2 | Qxb2 | +352 | +360 | 0 | 24 |  |
| englund-gambit-qb4 | 9 | trap_fall | Nbd2 | Bd2 | +165 | -360 | 525 | 21 |  |
| englund-gambit-qb4 | 10 | refutation | Qxf4 | Qxf4 | +364 | +377 | 0 | 24 |  |
| englund-knight-d5 | 11 | trap_move | Nd5 | Nd5 | +5 | +10 | 0 | 24 |  |
| englund-knight-d5 | 12 | trap_answer | Qe4 | Qe4 | +0 | +0 | 0 | 25 |  |
| englund-knight-d5 | 12 | trap_fall | Bb4+ | Qe4 | +0 | -254 | 254 | 23 |  |
| englund-knight-d5 | 13 | refutation | c3 | c3 | +242 | +244 | 0 | 25 |  |
| englund-knight-d5 | 12 | trap_fall | Kd8 | Qe4 | +0 | -634 | 634 | 23 |  |
| englund-knight-d5 | 13 | refutation | Nxf4 | Nxf4 | +653 | +635 | 18 | 22 |  |
| englund-knight-d5 | 12 | trap_fall | Qh6 | Qe4 | +0 | -233 | 233 | 24 |  |
| englund-knight-d5 | 13 | refutation | Nxc7+ | Nxc7+ | +232 | +250 | 0 | 24 |  |
| fishing-pole-trap | 10 | trap_move | h5 | Nf6 | -157 | -190 | 33 | 24 |  |
| fishing-pole-trap | 11 | trap_answer | c3 | c3 | +189 | +174 | 15 | 24 |  |
| fishing-pole-trap | 11 | trap_fall | hxg4 | c3 | +189 | -305 | 494 | 22 |  |
| fishing-pole-trap | 12 | refutation | hxg4 | hxg4 | +309 | +300 | 9 | 23 |  |
| fishing-pole-trap | 14 | refutation | Qh4 | Qh4 | +995 | +1014 | 0 | 20 |  |
| frankenstein-dracula-qh5 | 7 | trap_move | Qh5 | Qh5 | +7 | +16 | 0 | 27 |  |
| frankenstein-dracula-qh5 | 8 | trap_answer | Nd6 | Nd6 | -9 | -5 | 0 | 28 |  |
| frankenstein-dracula-qh5 | 8 | trap_fall | g6 | Nd6 | -9 | -463 | 454 | 20 |  |
| frankenstein-dracula-qh5 | 9 | refutation | Qxe5+ | Qxe5+ | +496 | +465 | 31 | 21 |  |
| frankenstein-dracula-qh5 | 8 | trap_fall | Qf6 | Nd6 | -9 | -435 | 426 | 25 |  |
| frankenstein-dracula-qh5 | 9 | refutation | Nxe4 | Nxe4 | +438 | +422 | 16 | 25 |  |
| frankenstein-dracula-qh5 | 8 | trap_fall | Qe7 | Nd6 | -9 | -247 | 238 | 28 |  |
| frankenstein-dracula-qh5 | 9 | refutation | Nxe4 | Nxe4 | +248 | +251 | 0 | 26 |  |
| frankenstein-dracula-qh5 | 8 | trap_fall | Nxc3 | Nd6 | -9 | mate -1 | 99990 | 28 |  |
| frankenstein-dracula-qh5 | 9 | refutation | Qxf7# | Qxf7# | mate 1 | mate 1 | 0 | 245 |  |
| fried-liver-attack | 13 | trap_move | Qf3+ | Qf3+ | +80 | +66 | 14 | 22 |  |
| fried-liver-attack | 14 | trap_answer | Ke6 | Ke6 | -71 | -73 | 2 | 22 |  |
| fried-liver-attack | 14 | trap_fall | Kg8 | Ke6 | -71 | mate -3 | 99926 | 23 |  |
| fried-liver-attack | 15 | refutation | Bxd5+ | Bxd5+ | mate 3 | mate 3 | 0 | 245 |  |
| fried-liver-attack | 17 | refutation | Qxd5+ | Qxd5+ | mate 2 | mate 2 | 0 | 245 |  |
| fried-liver-attack | 19 | refutation | Qxe6# | Qxe6# | mate 1 | mate 1 | 0 | 245 |  |
| fried-liver-attack | 14 | trap_fall | Ke8 | Ke6 | -71 | -261 | 190 | 21 |  |
| fried-liver-attack | 15 | refutation | Bxd5 | Bxd5 | +270 | +270 | 0 | 22 |  |
| fried-liver-attack | 14 | trap_fall | Qf6 | Ke6 | -71 | -251 | 180 | 23 |  |
| fried-liver-attack | 15 | refutation | Bxd5+ | Bxd5+ | +261 | +259 | 2 | 25 |  |
| herrstrom-gambit-e5 | 4 | trap_move | e5 | e5 | -154 | -148 | 0 | 25 |  |
| herrstrom-gambit-e5 | 5 | trap_answer | d4 | d4 | +158 | +158 | 0 | 26 |  |
| herrstrom-gambit-e5 | 5 | trap_fall | e4 | d4 | +158 | -262 | 420 | 25 |  |
| herrstrom-gambit-e5 | 6 | refutation | Qxg5 | Qxg5 | +294 | +288 | 6 | 26 |  |
| herrstrom-gambit-e5 | 5 | trap_fall | Ne4 | d4 | +158 | -50 | 208 | 23 |  |
| herrstrom-gambit-e5 | 6 | refutation | d5 | d5 | +47 | +31 | 16 | 23 |  |
| indian-early-e5 | 7 | trap_move | e5 | e5 | +170 | +159 | 11 | 24 |  |
| indian-early-e5 | 8 | trap_answer | Ng8 | Ng8 | -168 | -173 | 5 | 24 |  |
| indian-early-e5 | 8 | trap_fall | Nh5 | Ng8 | -168 | -407 | 239 | 21 |  |
| indian-early-e5 | 9 | refutation | g4 | g4 | +394 | +422 | 0 | 23 |  |
| indian-early-e5 | 8 | trap_fall | Ng4 | Ng8 | -168 | -445 | 277 | 24 |  |
| indian-early-e5 | 9 | refutation | Qxg4 | Qxg4 | +429 | +433 | 0 | 24 |  |
| indian-early-e5 | 8 | trap_fall | Nd5 | Ng8 | -168 | -458 | 290 | 24 |  |
| indian-early-e5 | 9 | refutation | Nxd5 | Nxd5 | +452 | +451 | 1 | 25 |  |
| italian-game-centre | 11 | trap_move | cxd4 | e5 | +1 | -8 | 9 | 27 |  |
| italian-game-centre | 12 | trap_answer | Bb4+ | Bb4+ | +1 | +12 | 0 | 26 |  |
| italian-game-centre | 12 | trap_fall | Bb6 | Bb4+ | +1 | -181 | 182 | 23 |  |
| italian-game-centre | 13 | refutation | d5 | d5 | +192 | +205 | 0 | 24 |  |
| italian-game-centre | 15 | refutation | e5 | e5 | +198 | +203 | 0 | 25 |  |
| italian-game-centre | 12 | trap_fall | Nxd4 | Bb4+ | +1 | -337 | 338 | 24 |  |
| italian-game-centre | 13 | refutation | Nxd4 | Nxd4 | +354 | +331 | 23 | 25 |  |
| italian-game-centre | 12 | trap_fall | Bxd4 | Bb4+ | +1 | -420 | 421 | 25 |  |
| italian-game-centre | 13 | refutation | Nxd4 | Nxd4 | +405 | +419 | 0 | 25 |  |
| jobava-london-early-nb5 | 6 | trap_move | c5 | Bf5 | +4 | -13 | 17 | 26 |  |
| jobava-london-early-nb5 | 7 | trap_answer | e3 | e3 | +7 | -3 | 10 | 25 |  |
| jobava-london-early-nb5 | 7 | trap_fall | Nb5 | e3 | +7 | -249 | 256 | 24 |  |
| jobava-london-early-nb5 | 8 | refutation | Qa5+ | Qa5+ | +247 | +248 | 0 | 26 |  |
| jobava-london-early-nb5 | 10 | refutation | cxd4 | cxd4 | +247 | +240 | 7 | 25 |  |
| kings-gambit-queen-h4 | 6 | trap_move | Qh4+ | Qh4+ | +93 | +85 | 8 | 24 |  |
| kings-gambit-queen-h4 | 7 | trap_answer | Ke2 | Ke2 | -96 | -103 | 7 | 23 |  |
| kings-gambit-queen-h4 | 7 | trap_fall | g3 | Ke2 | -96 | -324 | 228 | 23 |  |
| kings-gambit-queen-h4 | 8 | refutation | fxg3 | fxg3 | +327 | +334 | 0 | 24 |  |
| kings-gambit-queen-h4 | 10 | refutation | gxh2+ | gxh2+ | +340 | +347 | 0 | 24 |  |
| kings-indian-early-e5 | 9 | trap_move | e5 | Be3 | +61 | +15 | 46 | 24 |  |
| kings-indian-early-e5 | 10 | trap_answer | Ne8 | Ne8 | -14 | -25 | 11 | 25 |  |
| kings-indian-early-e5 | 10 | trap_fall | Nh5 | Ne8 | -14 | -360 | 346 | 24 |  |
| kings-indian-early-e5 | 11 | refutation | g4 | g4 | +355 | +345 | 10 | 26 |  |
| kings-indian-early-e5 | 10 | trap_fall | Ng4 | Ne8 | -14 | -384 | 370 | 25 |  |
| kings-indian-early-e5 | 11 | refutation | Qxg4 | Qxg4 | +377 | +376 | 1 | 26 |  |
| lasker-trap | 10 | trap_move | dxe3 | dxe3 | +3 | +6 | 0 | 28 |  |
| lasker-trap | 11 | trap_answer | fxe3 | fxe3 | -6 | -3 | 0 | 28 |  |
| lasker-trap | 11 | trap_fall | Bxb4 | fxe3 | -6 | -548 | 542 | 22 |  |
| lasker-trap | 12 | refutation | exf2+ | exf2+ | +548 | +547 | 1 | 23 |  |
| lasker-trap | 14 | refutation | fxg1=N+ | fxg1=N+ | +565 | +561 | 4 | 22 |  |
| legals-mate-bishop-h5 | 11 | trap_move | Nxe5 | Nxe5 | +204 | +211 | 0 | 26 |  |
| legals-mate-bishop-h5 | 12 | trap_answer | Nxe5 | Nxe5 | -208 | -209 | 1 | 25 |  |
| legals-mate-bishop-h5 | 12 | trap_fall | Bxd1 | Nxe5 | -208 | mate -2 | 99790 | 25 |  |
| legals-mate-bishop-h5 | 13 | refutation | Bxf7+ | Bxf7+ | mate 2 | mate 2 | 0 | 245 |  |
| legals-mate-bishop-h5 | 15 | refutation | Nd5# | Nd5# | mate 1 | mate 1 | 0 | 245 |  |
| legals-mate-h6 | 9 | trap_move | Nxe5 | Nxe5 | +229 | +214 | 15 | 24 |  |
| legals-mate-h6 | 10 | trap_answer | dxe5 | dxe5 | -227 | -225 | 0 | 26 |  |
| legals-mate-h6 | 10 | trap_fall | Bxd1 | dxe5 | -227 | mate -2 | 99771 | 26 |  |
| legals-mate-h6 | 11 | refutation | Bxf7+ | Bxf7+ | mate 2 | mate 2 | 0 | 245 |  |
| legals-mate-h6 | 13 | refutation | Nd5# | Nd5# | mate 1 | mate 1 | 0 | 245 |  |
| london-poisoned-b2 | 7 | trap_move | Nc3 | Nc3 | +71 | +91 | 0 | 25 |  |
| london-poisoned-b2 | 8 | trap_answer | Nf6 | e6 | -72 | -72 | 0 | 25 |  |
| london-poisoned-b2 | 8 | trap_fall | Qxb2 | e6 | -72 | -375 | 303 | 24 |  |
| london-poisoned-b2 | 9 | refutation | Nxd5 | Nxd5 | +392 | +392 | 0 | 24 |  |
| milner-barry-gambit | 13 | trap_move | cxd4 | O-O | +25 | +0 | 25 | 25 |  |
| milner-barry-gambit | 14 | trap_answer | Bd7 | Bd7 | +0 | +0 | 0 | 36 |  |
| milner-barry-gambit | 14 | trap_fall | Nxd4 | Bd7 | +0 | -345 | 345 | 24 |  |
| milner-barry-gambit | 15 | refutation | Nxd4 | Nxd4 | +312 | +334 | 0 | 23 |  |
| milner-barry-gambit | 17 | refutation | Bb5+ | Bb5+ | +676 | +667 | 9 | 21 |  |
| noahs-ark-trap | 14 | trap_move | exd4 | exd4 | -12 | -8 | 0 | 26 |  |
| noahs-ark-trap | 15 | trap_answer | c3 | a4 | +7 | +0 | 7 | 23 |  |
| noahs-ark-trap | 15 | trap_fall | Qxd4 | a4 | +7 | -306 | 313 | 21 |  |
| noahs-ark-trap | 16 | refutation | c5 | c5 | +287 | +264 | 23 | 23 |  |
| noahs-ark-trap | 18 | refutation | Be6 | Be6 | +317 | +309 | 8 | 22 |  |
| noahs-ark-trap | 20 | refutation | Bd7 | Bd7 | +312 | +331 | 0 | 25 |  |
| noahs-ark-trap | 22 | refutation | c4 | c4 | +325 | +323 | 2 | 25 |  |
| petrov-queen-f3 | 7 | trap_move | Qf3 | Qe2 | +49 | -28 | 77 | 24 |  |
| petrov-queen-f3 | 8 | trap_answer | Ng5 | Ng5 | +26 | +29 | 0 | 23 |  |
| petrov-queen-f3 | 8 | trap_fall | d5 | Ng5 | +26 | mate -1 | 100025 | 25 |  |
| petrov-queen-f3 | 9 | refutation | Qxf7# | Qxf7# | mate 1 | mate 1 | 0 | 245 |  |
| petrov-queen-f3 | 8 | trap_fall | Qf6 | Ng5 | +26 | -394 | 420 | 24 |  |
| petrov-queen-f3 | 9 | refutation | Qxe4 | Qxe4 | +381 | +403 | 0 | 25 |  |
| petrov-queen-f3 | 8 | trap_fall | f6 | Ng5 | +26 | -383 | 409 | 21 |  |
| petrov-queen-f3 | 9 | refutation | Qh5+ | Qh5+ | +393 | +398 | 0 | 24 |  |
| petrov-queen-f3 | 11 | refutation | Nxg6 | Nxg6 | +394 | +382 | 12 | 21 |  |
| petrov-queen-f3 | 8 | trap_fall | d6 | Ng5 | +26 | mate -1 | 100025 | 25 |  |
| petrov-queen-f3 | 9 | refutation | Qxf7# | Qxf7# | mate 1 | mate 1 | 0 | 245 |  |
| philidor-knight-g5 | 7 | trap_move | Ng5 | Nc3 | +28 | -16 | 44 | 27 |  |
| philidor-knight-g5 | 8 | trap_answer | d5 | d5 | +27 | +18 | 9 | 27 |  |
| philidor-knight-g5 | 8 | trap_fall | Be6 | d5 | +27 | -207 | 234 | 27 |  |
| philidor-knight-g5 | 9 | refutation | Nxe6 | Nxe6 | +216 | +208 | 8 | 25 |  |
| philidor-knight-g5 | 11 | refutation | Bxe6 | Bxe6 | +205 | +214 | 0 | 24 |  |
| philidor-knight-g5 | 8 | trap_fall | h6 | d5 | +27 | -437 | 464 | 23 |  |
| philidor-knight-g5 | 9 | refutation | Nxf7 | Nxf7 | +418 | +443 | 0 | 24 |  |
| philidor-knight-g5 | 8 | trap_fall | Bg4 | d5 | +27 | -234 | 261 | 26 |  |
| philidor-knight-g5 | 9 | refutation | Bxf7+ | Bxf7+ | +247 | +237 | 10 | 24 |  |
| philidor-knight-g5 | 11 | refutation | f3 | f3 | +245 | +243 | 2 | 25 |  |
| philidor-knight-g5 | 8 | trap_fall | Qe7 | d5 | +27 | -222 | 249 | 25 |  |
| philidor-knight-g5 | 9 | refutation | Bxf7+ | Bxf7+ | +231 | +222 | 9 | 25 |  |
| pirc-knight-e5-f4 | 9 | trap_move | f4 | f4 | +127 | +117 | 10 | 25 |  |
| pirc-knight-e5-f4 | 10 | trap_answer | Ned7 | Ned7 | -127 | -117 | 0 | 25 |  |
| pirc-knight-e5-f4 | 10 | trap_fall | Neg4 | Ned7 | -127 | -305 | 178 | 24 |  |
| pirc-knight-e5-f4 | 11 | refutation | Bb5+ | Bb5+ | +299 | +289 | 10 | 22 |  |
| pirc-knight-e5-f4 | 13 | refutation | Bxd7+ | Bxd7+ | +294 | +303 | 0 | 21 |  |
| pirc-knight-e5-f4 | 15 | refutation | h3 | h3 | +303 | +302 | 1 | 22 |  |
| pirc-knight-e5-f4 | 10 | trap_fall | Bg4 | Ned7 | -127 | -310 | 183 | 20 |  |
| pirc-knight-e5-f4 | 11 | refutation | Qd4 | Qd4 | +309 | +306 | 3 | 20 |  |
| ponziani-caro-bd7 | 8 | trap_move | Bd7 | Bd7 | +27 | +22 | 5 | 26 |  |
| ponziani-caro-bd7 | 9 | trap_answer | exd5 | exd5 | -27 | -29 | 2 | 26 |  |
| ponziani-caro-bd7 | 9 | trap_fall | Bb5 | exd5 | -27 | -204 | 177 | 25 |  |
| ponziani-caro-bd7 | 10 | refutation | a6 | a6 | +207 | +201 | 6 | 27 |  |
| ponziani-caro-bd7 | 9 | trap_fall | Nxe5 | exd5 | -27 | -464 | 437 | 22 |  |
| ponziani-caro-bd7 | 10 | refutation | Nxe5 | Nxe5 | +443 | +451 | 0 | 25 |  |
| queen-f3-against-g6 | 5 | trap_move | Qf3 | Nf3 | +26 | -28 | 54 | 24 |  |
| queen-f3-against-g6 | 6 | trap_answer | e6 | e6 | +25 | +24 | 1 | 24 |  |
| queen-f3-against-g6 | 6 | trap_fall | Nf6 | e6 | +25 | -294 | 319 | 24 |  |
| queen-f3-against-g6 | 7 | refutation | e5 | e5 | +292 | +300 | 0 | 28 |  |
| queen-f3-against-g6 | 6 | trap_fall | f6 | e6 | +25 | -138 | 163 | 24 |  |
| queen-f3-against-g6 | 7 | refutation | d4 | d4 | +140 | +146 | 0 | 24 |  |
| queens-gambit-accepted-qf3 | 11 | trap_move | Qf3 | Qf3 | +326 | +291 | 35 | 25 |  |
| queens-gambit-accepted-qf3 | 12 | trap_answer | Qc7 | Qc7 | -307 | -315 | 8 | 23 |  |
| queens-gambit-accepted-qf3 | 12 | trap_fall | Qa5+ | Qc7 | -307 | -833 | 526 | 23 |  |
| queens-gambit-accepted-qf3 | 13 | refutation | Rxa5 | Rxa5 | +835 | +811 | 24 | 24 |  |
| queens-gambit-accepted-qf3 | 12 | trap_fall | Bb7 | Qc7 | -307 | -496 | 189 | 25 |  |
| queens-gambit-accepted-qf3 | 13 | refutation | Qxb7 | Qxb7 | +502 | +498 | 4 | 25 |  |
| queens-gambit-accepted-queen-h4 | 10 | trap_move | Qh4 | Nf6 | -17 | -87 | 70 | 26 |  |
| queens-gambit-accepted-queen-h4 | 11 | trap_answer | Qc2 | Qc2 | +69 | +87 | 0 | 25 |  |
| queens-gambit-accepted-queen-h4 | 11 | trap_fall | g3 | Qc2 | +69 | -521 | 590 | 23 |  |
| queens-gambit-accepted-queen-h4 | 12 | refutation | Qxe4+ | Qxe4+ | +504 | +516 | 0 | 24 |  |
| queens-gambit-accepted-queen-h4 | 11 | trap_fall | Nh3 | Qc2 | +69 | -403 | 472 | 24 |  |
| queens-gambit-accepted-queen-h4 | 12 | refutation | Bxh3 | Bxh3 | +374 | +364 | 10 | 23 |  |
| queens-gambit-accepted-queen-h4 | 11 | trap_fall | Be3 | Qc2 | +69 | -387 | 456 | 24 |  |
| queens-gambit-accepted-queen-h4 | 12 | refutation | Bxe3 | Bxe3 | +390 | +390 | 0 | 24 |  |
| scholars-mate-bishop-c5 | 5 | trap_move | Qh5 | Nf3 | +19 | -19 | 38 | 24 |  |
| scholars-mate-bishop-c5 | 6 | trap_answer | Qe7 | Qe7 | +22 | +19 | 3 | 25 |  |
| scholars-mate-bishop-c5 | 6 | trap_fall | g6 | Qe7 | +22 | -540 | 562 | 23 |  |
| scholars-mate-bishop-c5 | 7 | refutation | Qxe5+ | Qxe5+ | +558 | +554 | 4 | 23 |  |
| scholars-mate-bishop-c5 | 6 | trap_fall | Nh6 | Qe7 | +22 | -394 | 416 | 23 |  |
| scholars-mate-bishop-c5 | 7 | refutation | d4 | d4 | +428 | +403 | 25 | 25 |  |
| scholars-mate-bishop-c5 | 9 | refutation | Bxh6 | Bxh6 | +448 | +434 | 14 | 25 |  |
| scholars-mate-bishop-c5 | 6 | trap_fall | Nf6 | Qe7 | +22 | mate -1 | 100021 | 26 |  |
| scholars-mate-bishop-c5 | 7 | refutation | Qxf7# | Qxf7# | mate 1 | mate 1 | 0 | 245 |  |
| scholars-mate-h6 | 5 | trap_move | Qh5 | Nf3 | +71 | +16 | 55 | 25 |  |
| scholars-mate-h6 | 6 | trap_answer | Qe7 | Qe7 | -21 | -12 | 0 | 25 |  |
| scholars-mate-h6 | 6 | trap_fall | g6 | Qe7 | -21 | -490 | 469 | 24 |  |
| scholars-mate-h6 | 7 | refutation | Qxe5+ | Qxe5+ | +490 | +501 | 0 | 24 |  |
| scholars-mate-h6 | 9 | refutation | Qxh8 | Qxh8 | +481 | +464 | 17 | 23 |  |
| scholars-mate-h6 | 6 | trap_fall | Nf6 | Qe7 | -21 | mate -1 | 99978 | 25 |  |
| scholars-mate-h6 | 7 | refutation | Qxf7# | Qxf7# | mate 1 | mate 1 | 0 | 245 |  |
| scholars-mate-h6 | 6 | trap_fall | Nc6 | Qe7 | -21 | mate -1 | 99978 | 25 |  |
| scholars-mate-h6 | 7 | refutation | Qxf7# | Qxf7# | mate 1 | mate 1 | 0 | 245 |  |
| scotch-steinitz-qh4 | 10 | trap_move | Bb4 | Bb4 | -87 | -70 | 0 | 23 |  |
| scotch-steinitz-qh4 | 11 | trap_answer | Be2 | Be2 | +76 | +78 | 0 | 23 |  |
| scotch-steinitz-qh4 | 11 | trap_fall | g3 | Be2 | +76 | -147 | 223 | 23 |  |
| scotch-steinitz-qh4 | 12 | refutation | Qxe4+ | Qxe4+ | +155 | +143 | 12 | 26 |  |
| scotch-steinitz-qh4 | 11 | trap_fall | Bd2 | Be2 | +76 | -309 | 385 | 23 |  |
| scotch-steinitz-qh4 | 12 | refutation | Nxd4 | Nxd4 | +307 | +328 | 0 | 24 |  |
| scotch-steinitz-qh4 | 11 | trap_fall | Bd3 | Be2 | +76 | -306 | 382 | 23 |  |
| scotch-steinitz-qh4 | 12 | refutation | Nxd4 | Nxd4 | +320 | +305 | 15 | 24 |  |
| sicilian-nimzowitsch-nb6 | 8 | trap_move | Nb6 | Nb6 | -21 | -25 | 4 | 26 |  |
| sicilian-nimzowitsch-nb6 | 9 | trap_answer | d3 | d3 | +21 | +24 | 0 | 26 |  |
| sicilian-nimzowitsch-nb6 | 9 | trap_fall | Bb3 | d3 | +21 | -328 | 349 | 23 |  |
| sicilian-nimzowitsch-nb6 | 10 | refutation | c4 | c4 | +316 | +325 | 0 | 23 |  |
| sicilian-nimzowitsch-nb6 | 9 | trap_fall | Bxf7+ | d3 | +21 | -258 | 279 | 25 |  |
| sicilian-nimzowitsch-nb6 | 10 | refutation | Kxf7 | Kxf7 | +257 | +257 | 0 | 27 |  |
| sicilian-nimzowitsch-nb6 | 9 | trap_fall | Ng5 | d3 | +21 | -389 | 410 | 23 |  |
| sicilian-nimzowitsch-nb6 | 10 | refutation | Nxc4 | Nxc4 | +374 | +392 | 0 | 25 |  |
| slav-exchange-d5 | 11 | trap_move | d5 | d5 | +44 | +49 | 0 | 25 |  |
| slav-exchange-d5 | 12 | trap_answer | Nb8 | Nb8 | -32 | -42 | 10 | 23 |  |
| slav-exchange-d5 | 12 | trap_fall | Nb4 | Nb8 | -32 | -410 | 378 | 23 |  |
| slav-exchange-d5 | 13 | refutation | Qa4+ | Qa4+ | +390 | +402 | 0 | 24 |  |
| slav-exchange-d5 | 15 | refutation | Qxb4 | Qxb4 | +398 | +393 | 5 | 24 |  |
| slav-queen-b3 | 11 | trap_move | Qb3 | Qb3 | +85 | +79 | 6 | 24 |  |
| slav-queen-b3 | 12 | trap_answer | Bc8 | Bc8 | -78 | -87 | 9 | 24 |  |
| slav-queen-b3 | 12 | trap_fall | b6 | Bc8 | -78 | -258 | 180 | 24 |  |
| slav-queen-b3 | 13 | refutation | e4 | e4 | +283 | +274 | 9 | 25 |  |
| slav-queen-b3 | 15 | refutation | Ne5 | Ne5 | +266 | +260 | 6 | 24 |  |
| slav-queen-b3 | 12 | trap_fall | Qd7 | Bc8 | -78 | -271 | 193 | 24 |  |
| slav-queen-b3 | 13 | refutation | Ne5 | Ne5 | +253 | +261 | 0 | 26 |  |
| smith-morra-e5 | 11 | trap_move | Nf3 | e5 | +47 | +10 | 37 | 24 |  |
| smith-morra-e5 | 12 | trap_answer | e6 | e6 | -2 | -3 | 1 | 26 |  |
| smith-morra-e5 | 12 | trap_fall | g6 | e6 | -2 | -237 | 235 | 25 |  |
| smith-morra-e5 | 13 | refutation | e5 | e5 | +265 | +250 | 15 | 25 |  |
| smith-morra-e5 | 15 | refutation | Bxf7+ | Bxf7+ | +551 | +531 | 20 | 23 |  |
| smith-morra-e5 | 17 | refutation | Qxd8 | Qxd8 | +517 | +556 | 0 | 22 |  |
| smith-morra-e5 | 12 | trap_fall | a6 | e6 | -2 | -174 | 172 | 24 |  |
| smith-morra-e5 | 13 | refutation | e5 | e5 | +177 | +160 | 17 | 24 |  |
| smith-morra-e5 | 15 | refutation | Bxf7+ | Bxf7+ | +558 | +560 | 0 | 23 |  |
| smith-morra-e5 | 17 | refutation | Qxd8 | Qxd8 | +549 | +555 | 0 | 22 |  |
| smith-morra-e5 | 12 | trap_fall | h6 | e6 | -2 | -207 | 205 | 24 |  |
| smith-morra-e5 | 13 | refutation | e5 | e5 | +214 | +232 | 0 | 25 |  |
| smith-morra-e5 | 15 | refutation | Bxf7+ | Bxf7+ | +498 | +510 | 0 | 22 |  |
| smith-morra-e5 | 17 | refutation | Qxd8 | Qxd8 | +498 | +490 | 8 | 21 |  |
| stafford-gambit-bg5 | 10 | trap_move | Bc5 | Qe7 | -186 | -193 | 7 | 24 |  |
| stafford-gambit-bg5 | 11 | trap_answer | Be2 | Be2 | +198 | +192 | 6 | 24 |  |
| stafford-gambit-bg5 | 11 | trap_fall | Bg5 | Be2 | +198 | -406 | 604 | 25 |  |
| stafford-gambit-bg5 | 12 | refutation | Nxe4 | Nxe4 | +385 | +404 | 0 | 24 |  |
| stafford-gambit-bg5 | 14 | refutation | Bxf2+ | Bxf2+ | mate 2 | mate 2 | 0 | 245 |  |
| stafford-gambit-bg5 | 16 | refutation | Bg4# | Bg4# | mate 1 | mate 1 | 0 | 245 |  |
| stafford-gambit-bg5 | 11 | trap_fall | Nc3 | Be2 | +198 | -95 | 293 | 25 |  |
| stafford-gambit-bg5 | 12 | refutation | Ng4 | Ng4 | +83 | +104 | 0 | 24 |  |
| stafford-gambit-e5 | 10 | trap_move | Ne4 | Nd5 | -95 | -213 | 118 | 24 |  |
| stafford-gambit-e5 | 11 | trap_answer | d4 | d4 | +203 | +219 | 0 | 24 |  |
| stafford-gambit-e5 | 11 | trap_fall | d3 | d4 | +203 | -322 | 525 | 24 |  |
| stafford-gambit-e5 | 12 | refutation | Bc5 | Bc5 | +331 | +317 | 14 | 25 |  |
| stafford-gambit-e5 | 14 | refutation | Bxf2+ | Bxf2+ | +446 | +414 | 32 | 24 |  |
| stafford-gambit-e5 | 16 | refutation | Qxd1 | Qxd1 | +448 | +422 | 26 | 24 |  |
| stafford-gambit-e5 | 11 | trap_fall | Bd3 | d4 | +203 | +52 | 151 | 24 |  |
| stafford-gambit-e5 | 12 | refutation | Qd4 | Qd4 | -48 | -53 | 5 | 26 |  |
| stafford-gambit-e5 | 11 | trap_fall | f3 | d4 | +203 | -311 | 514 | 24 |  |
| stafford-gambit-e5 | 12 | refutation | Qh4+ | Qh4+ | +354 | +314 | 40 | 26 |  |
| stafford-gambit-e5 | 14 | refutation | Nxg3 | Nxg3 | +316 | +309 | 7 | 25 |  |
| stafford-gambit-e5 | 16 | refutation | Qxh1 | Qxh1 | +342 | +343 | 0 | 27 |  |
| stafford-gambit-e5 | 11 | trap_fall | Bc4 | d4 | +203 | +34 | 169 | 24 |  |
| stafford-gambit-e5 | 12 | refutation | Bc5 | Bc5 | -53 | -37 | 0 | 24 |  |
| stafford-gambit-nc3 | 10 | trap_move | Bc5 | Bc5 | -177 | -174 | 0 | 22 |  |
| stafford-gambit-nc3 | 11 | trap_answer | h3 | h3 | +180 | +185 | 0 | 23 |  |
| stafford-gambit-nc3 | 11 | trap_fall | Bc4 | h3 | +180 | -87 | 267 | 22 |  |
| stafford-gambit-nc3 | 12 | refutation | Ng4 | Ng4 | +73 | +76 | 0 | 22 |  |
| stafford-gambit-nc3 | 11 | trap_fall | d3 | h3 | +180 | -112 | 292 | 24 |  |
| stafford-gambit-nc3 | 12 | refutation | Ng4 | Ng4 | +83 | +104 | 0 | 24 |  |
| stafford-gambit-nc3 | 11 | trap_fall | e5 | h3 | +180 | -282 | 462 | 23 |  |
| stafford-gambit-nc3 | 12 | refutation | Ng4 | Ng4 | +281 | +281 | 0 | 26 |  |
| steinitz-gambit-queen-h4 | 8 | trap_move | Qh4+ | Qh4+ | +29 | +79 | 0 | 23 |  |
| steinitz-gambit-queen-h4 | 9 | trap_answer | Ke2 | Ke2 | -52 | -27 | 0 | 23 |  |
| steinitz-gambit-queen-h4 | 9 | trap_fall | g3 | Ke2 | -52 | -338 | 286 | 21 |  |
| steinitz-gambit-queen-h4 | 10 | refutation | fxg3 | fxg3 | +352 | +355 | 0 | 24 |  |
| steinitz-gambit-queen-h4 | 12 | refutation | g2+ | g2+ | +350 | +343 | 7 | 22 |  |
| steinitz-gambit-queen-h4 | 9 | trap_fall | Kd2 | Ke2 | -52 | -263 | 211 | 23 |  |
| steinitz-gambit-queen-h4 | 10 | refutation | Nxd4 | Nxd4 | +266 | +294 | 0 | 26 |  |
| tennison-gambit-f7 | 9 | trap_move | Bxd3 | Bxd3 | -114 | -113 | 0 | 25 |  |
| tennison-gambit-f7 | 10 | trap_answer | Nc6 | Nc6 | +116 | +113 | 3 | 25 |  |
| tennison-gambit-f7 | 10 | trap_fall | h6 | Nc6 | +116 | -289 | 405 | 18 |  |
| tennison-gambit-f7 | 11 | refutation | Nxf7 | Nxf7 | +293 | +291 | 2 | 20 |  |
| tennison-gambit-f7 | 13 | refutation | Bg6+ | Bg6+ | +297 | +283 | 14 | 20 |  |
| tennison-gambit-f7 | 15 | refutation | Qxd8 | Qxd8 | +293 | +289 | 4 | 23 |  |
| tennison-gambit-f7 | 10 | trap_fall | e5 | Nc6 | +116 | -199 | 315 | 25 |  |
| tennison-gambit-f7 | 11 | refutation | Bb5+ | Bb5+ | +188 | +190 | 0 | 25 |  |
| tennison-gambit-f7 | 13 | refutation | Bc4 | Bc4 | +186 | +197 | 0 | 26 |  |
| tennison-gambit-f7 | 10 | trap_fall | g6 | Nc6 | +116 | -130 | 246 | 25 |  |
| tennison-gambit-f7 | 11 | refutation | Nxf7 | Nxf7 | +105 | +114 | 0 | 23 |  |
| tennison-gambit-f7 | 13 | refutation | Bxg6+ | Bxg6+ | +299 | +305 | 0 | 24 |  |
| tennison-gambit-f7 | 15 | refutation | Qxd8 | Qxd8 | +286 | +314 | 0 | 25 |  |
| traxler-king-hunt | 12 | trap_move | Nxe4+ | Nxe4+ | -16 | -7 | 0 | 23 |  |
| traxler-king-hunt | 13 | trap_answer | Kg1 | Ke3 | +16 | +0 | 16 | 23 |  |
| traxler-king-hunt | 13 | trap_fall | Ke1 | Ke3 | +16 | -615 | 631 | 19 |  |
| traxler-king-hunt | 14 | refutation | Qh4+ | Qh4+ | +599 | +633 | 0 | 20 |  |
| traxler-king-hunt | 16 | refutation | Nxg3 | Nxg3 | +642 | +628 | 14 | 23 |  |
| traxler-king-hunt | 18 | refutation | Qxh1+ | Qxh1+ | +615 | +641 | 0 | 23 |  |
| traxler-king-hunt | 13 | trap_fall | Kf1 | Ke3 | +16 | -206 | 222 | 23 |  |
| traxler-king-hunt | 14 | refutation | Qh4 | Qh4 | +205 | +233 | 0 | 24 |  |
| traxler-king-hunt | 13 | trap_fall | Ke2 | Ke3 | +16 | -480 | 496 | 18 |  |
| traxler-king-hunt | 14 | refutation | Nd4+ | Nd4+ | +464 | +463 | 1 | 22 |  |
| vienna-gambit-e5 | 7 | trap_move | e5 | e5 | +56 | +70 | 0 | 26 |  |
| vienna-gambit-e5 | 8 | trap_answer | Ng8 | Ng8 | -77 | -55 | 0 | 25 |  |
| vienna-gambit-e5 | 8 | trap_fall | Ng4 | Ng8 | -77 | -382 | 305 | 23 |  |
| vienna-gambit-e5 | 9 | refutation | Qxg4 | Qxg4 | +385 | +392 | 0 | 26 |  |
| vienna-gambit-e5 | 8 | trap_fall | Nh5 | Ng8 | -77 | -370 | 293 | 24 |  |
| vienna-gambit-e5 | 9 | refutation | Qxh5 | Qxh5 | +377 | +401 | 0 | 22 |  |
| vienna-gambit-e5 | 8 | trap_fall | Nd5 | Ng8 | -77 | -321 | 244 | 25 |  |
| vienna-gambit-e5 | 9 | refutation | Nxd5 | Nxd5 | +327 | +308 | 19 | 24 |  |
