"""Main entry point for MySQL Database AI Agent"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.cli.interface import CLIInterface


def main():
    """Main entry point"""
    # Run CLI interface (no config file needed - uses interactive setup)
    cli = CLIInterface()
    cli.run()


if __name__ == "__main__":
    main()

