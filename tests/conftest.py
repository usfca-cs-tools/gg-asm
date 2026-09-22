import sys
from pathlib import Path

# scripts/llvm_ref.py provides reference words from llvm-mc
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
