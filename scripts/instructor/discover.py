import sys

from postech_lab.cli import main

raise SystemExit(main(["doctor", *sys.argv[1:]]))
