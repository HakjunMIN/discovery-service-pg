"""Run the validated SPC/E water-216 demo and save log.lammps, thermo.csv, plot and summary to an output directory."""
import csv, json, os, shutil, subprocess, sys, time
from pathlib import Path

src = Path(__file__).resolve().parent
out = Path(sys.argv[1] if len(sys.argv) > 1 else "/app/outputs")
steps = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
if not 100 <= steps <= 20000:
    sys.exit("steps must be between 100 and 20000")
out.mkdir(parents=True, exist_ok=True)
for name in ("water216.data", "in.water216"):
    shutil.copy(src / name, out / name)
env = dict(os.environ, OMP_NUM_THREADS=os.environ.get("OMP_NUM_THREADS", "2"))
t0 = time.time()
proc = subprocess.run(["lmp", "-in", "in.water216", "-var", "steps", str(steps), "-log", "log.lammps"],
                      cwd=out, env=env, capture_output=True, text=True)
wall = time.time() - t0
(out / "lmp_stdout.txt").write_text(proc.stdout + proc.stderr)
rows, header = [], None
for line in (out / "log.lammps").read_text().splitlines():
    parts = line.split()
    if parts[:2] == ["Step", "Temp"]:
        header = parts
        continue
    if header and len(parts) == len(header):
        try:
            rows.append([float(x) for x in parts])
        except ValueError:
            header = None
    elif header and rows:
        header = None
with (out / "thermo.csv").open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Step", "Temp", "TotEng", "PotEng", "KinEng", "Press", "Density"])
    w.writerows(rows)
summary = {"returncode": proc.returncode, "steps_requested": steps, "thermo_rows": len(rows),
           "wall_seconds": round(wall, 2), "last": dict(zip(["Step", "Temp", "TotEng", "PotEng"], rows[-1][:4])) if rows else None}
if rows:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 1, sharex=True, figsize=(6, 5))
    ax[0].plot([r[0] for r in rows], [r[1] for r in rows]); ax[0].set_ylabel("Temp (K)")
    ax[1].plot([r[0] for r in rows], [r[2] for r in rows], label="TotEng")
    ax[1].plot([r[0] for r in rows], [r[3] for r in rows], label="PotEng"); ax[1].legend()
    ax[1].set_ylabel("kcal/mol"); ax[1].set_xlabel("Step")
    fig.tight_layout(); fig.savefig(out / "temp_energy.png", dpi=120)
(out / "summary.json").write_text(json.dumps(summary, indent=2))
print(json.dumps(summary))
if proc.returncode != 0 or summary["last"] is None or summary["last"]["Step"] != steps:
    print((proc.stdout + proc.stderr)[-2000:], file=sys.stderr)
    sys.exit(1)
