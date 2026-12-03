"""Flag stroke rows that are camera cuts or tracking glitches, then write median tables (my own rule).

The stand-in footage is an edited coaching video, so some 'strokes' are really jumps between shots. A row is flagged
when the wrist moves faster than 25 torso lengths per second (a cut, not a swing) or when the wrist lands more than
2.5 torso lengths from the hips at the stroke peak (the skeleton has jumped to the wrong place)."""
import csv, statistics, sys
from pathlib import Path

M = ["wrist_speed_torso_per_s", "shoulder_turn_deg", "hip_turn_deg", "knee_flex_deg", "wrist_side_torso", "wrist_above_hip_torso"]

def artifact(r):
    return float(r["wrist_speed_torso_per_s"]) > 25 or abs(float(r["wrist_side_torso"])) > 2.5 or abs(float(r["wrist_above_hip_torso"])) > 2.5

out = ["# Screened medians (flagged rows removed)", "", "| clip | rows | kept | " + " | ".join(M) + " |", "|---|---:|---:|" + "---:|" * len(M)]
for name in sys.argv[1:]:
    rows = list(csv.DictReader(open(f"outputs/{name}_strokes.csv")))
    with open(f"outputs/{name}_screened.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) + ["flagged"]); w.writeheader()
        w.writerows({**r, "flagged": "yes" if artifact(r) else "no"} for r in rows)
    kept = [r for r in rows if not artifact(r)]
    med = [f"{statistics.median(float(r[m]) for r in kept):.2f}" if kept else "n/a" for m in M]
    out.append(f"| {name} | {len(rows)} | {len(kept)} | " + " | ".join(med) + " |")
Path("outputs/screened_medians.md").write_text("\n".join(out) + "\n"); print("\n".join(out))
