"""Run with: python3 budget.py --help"""

import sys
from pathlib import Path

# so Python can find the package inside src/
sys.path.insert(0, str(Path(__file__).parent / "src"))

from budget_manager.cli import main

sys.exit(main())
