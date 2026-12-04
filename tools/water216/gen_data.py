"""Regenerate bundle/water216.data: 216 SPC/E molecules on a 6x6x6 lattice in an 18.63 A box."""
import math
from pathlib import Path

L, n = 18.63, 6
a = L / n
dx, dz = math.sin(math.radians(109.47 / 2)), math.cos(math.radians(109.47 / 2))
atoms, bonds, angles = [], [], []
m = 0
for i in range(n):
    for j in range(n):
        for k in range(n):
            m += 1
            o = ((i + 0.5) * a, (j + 0.5) * a, (k + 0.25) * a)
            b = len(atoms) + 1
            atoms += [(b, m, 1, -0.8476, *o),
                      (b + 1, m, 2, 0.4238, o[0] + dx, o[1], o[2] + dz),
                      (b + 2, m, 2, 0.4238, o[0] - dx, o[1], o[2] + dz)]
            bonds += [(b, b + 1), (b, b + 2)]
            angles.append((b + 1, b, b + 2))
with open(Path(__file__).parent / "bundle" / "water216.data", "w") as f:
    f.write(f"SPC/E water 216 molecules, 6x6x6 lattice\n\n{len(atoms)} atoms\n{len(bonds)} bonds\n{len(angles)} angles\n\n2 atom types\n1 bond types\n1 angle types\n\n")
    f.write(f"0.0 {L} xlo xhi\n0.0 {L} ylo yhi\n0.0 {L} zlo zhi\n\nMasses\n\n1 15.9994\n2 1.008\n\nAtoms # full\n\n")
    f.writelines(f"{t[0]} {t[1]} {t[2]} {t[3]} {t[4]:.6f} {t[5]:.6f} {t[6]:.6f}\n" for t in atoms)
    f.write("\nBonds\n\n"); f.writelines(f"{i+1} 1 {x} {y}\n" for i, (x, y) in enumerate(bonds))
    f.write("\nAngles\n\n"); f.writelines(f"{i+1} 1 {x} {y} {z}\n" for i, (x, y, z) in enumerate(angles))
