import sys
from pathlib import Path

# Project modules (ngram.py, onbellek.py) live in the repository root.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
