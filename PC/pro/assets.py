"""Check or download the game's Octo asset files for Reawakened Pro (the launcher's old Check assets and Download assets).

    python pro/assets.py steam --check [--game <Steam FF7EC folder>]
    python pro/assets.py steam [--game <Steam FF7EC folder>]

Files land in gameassets/blobs/<platform>/<revision>/<md5>, where the server looks for them. The catalog is the newest
gameassets/fileindex/<platform>/<revision>/catalog.pb. Run with --help for every option.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _assets import main

if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] not in ('steam', 'android', 'ios'):
        raise SystemExit('usage: assets.py steam|android|ios [options]')
    sys.exit(main(sys.argv[1], sys.argv[2:]))
