# Coaching report (written by me from the numbers below)

Inputs: `outputs/*_strokes.csv` from `swing_analyzer.py`, the flagged copies in `outputs/*_screened.csv`, the medians in `outputs/screened_medians.md` and the contact sheets in `docs/`. All distances are in torso lengths (shoulder midpoint to hip midpoint). Turns are estimated from how narrow the shoulders or hips look from the camera, so they're rough.

## What the numbers say (medians of the rows that weren't flagged)

| | Forehand demos (16 of 17 rows) | Backhand demos (18 of 19) | Pro rally (6 of 6) |
|---|---:|---:|---:|
| Wrist speed at the stroke peak (torso/s) | 3.56 | 6.40 | 10.87 |
| Shoulder turn (deg, rough) | 42.4 | 48.5 | 81.4 |
| Hip turn (deg, rough) | 34.6 | 42.0 | 80.1 |
| Knee flex at the peak (deg) | 42.9 | 16.5 | 34.1 |

## Can I compare the player with the pro? No.

- The "player" clips are an edited coaching video. They contain camera cuts and possible slow motion, and the playback speed is unknown, so wrist speed can't be compared with real-time match footage.
- The pro clip is filmed from far away and side-on, from a different angle. The rough turn estimate depends a lot on camera angle. The pro's turn being almost twice as large may be mostly that.
- Knee flex in the forehand clip swings from 7° to 165° between rows, which is tracking noise as much as technique.

So **no coaching cue is supported by this footage.** If I had to name one thing to film first, it would be knee bend at contact. The forehand median (43°) is higher than the backhand's (16°) in the same video, which is the kind of within-player difference this method can show, but even that needs real, uncut footage to check.

## What would make this a real comparison

1. The same player, filmed by me, real-time, one fixed camera behind the baseline, at least 10 forehands.
2. A pro clip from the same camera angle.
3. Then compare knee flex and turn medians, practise one cue, and film again (the retest the project asks for). That retest wasn't done: there's no "after" footage.
