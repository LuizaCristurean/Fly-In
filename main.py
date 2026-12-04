"""Entry point of the Fly-in drone simulation."""

import sys

from fly_in.cli import FlyInCli

if __name__ == "__main__":
    sys.exit(FlyInCli().run(sys.argv[1:]))
