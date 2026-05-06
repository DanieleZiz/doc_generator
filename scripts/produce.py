import sys
from pathlib import Path

# Add the project root to sys.path so we can import 'generator'
sys.path.append(str(Path(__file__).parent.parent))

from generator.cli import app

if __name__ == "__main__":
    app()
