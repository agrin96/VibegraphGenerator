import sys
from pathlib import Path

# Ensure sibling components are importable
sys.path.insert(0, str(Path(__file__).parent))

from main_c0 import main
main()
