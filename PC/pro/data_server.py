"""Download asset files or game data from the data server for Reawakened Pro (its Download buttons):

    python pro/data_server.py assets steam [--game <Steam FF7EC folder>]
    python pro/data_server.py gamedata
    python pro/data_server.py restored [steam|android|ios …]

The address is the one saved in the Pro window (data-server.txt in the server folder). The work is
engine/remote_data.py's; run with --help for every option.
"""
import os
import sys
from pathlib import Path

ROOT = Path(os.environ.get('EC_HOME') or Path(__file__).resolve().parent.parent)
sys.path.insert(0, str(ROOT))
from engine.remote_data import main      # noqa: E402

if __name__ == '__main__':
    sys.exit(main())
