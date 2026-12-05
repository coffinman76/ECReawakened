"""Apply each explicitly installed optional outfit independently."""
from engine import costume_poc

PACKS = costume_poc.PACKS

def begin_start(root):
    for pack in PACKS: costume_poc.begin_start(root, pack=pack)

def fallback_version(root):
    return tuple(costume_poc.fallback_version(root, pack=pack) for pack in PACKS)

def apply_recipe(root, recipe):
    # Each outfit is a stage of its own in the start-up timing (engine/startup_timing.py), logged with Detailed
    # logging only; costume_poc.STATS says what the whole step read and hashed.
    from engine import startup_timing
    before = dict(costume_poc.STATS)
    for pack in PACKS:
        with startup_timing.stage(pack):
            costume_poc.apply_recipe(root, recipe, pack=pack)
    _note_work(startup_timing, before)


def _note_work(startup_timing, before):
    """On the stage that is open (the outfit step being timed): what it read and hashed, and what it did not need to."""
    work = {key: costume_poc.STATS[key] - before.get(key, 0) for key in costume_poc.STATS}
    startup_timing.annotate(**{key.replace('_', ' '): value for key, value in work.items() if value})

def extend(registry, root, log=None):
    # All of them in one go (costume_poc.extend_all): the same lists as extending for each outfit in turn, without
    # reading and checking every list again for every outfit.
    from engine import startup_timing
    before = dict(costume_poc.STATS)
    try:
        return costume_poc.extend_all(registry, root, log, PACKS)
    finally:
        _note_work(startup_timing, before)


def extend_one_by_one(registry, root, log=None):
    """The lists as they were made before extend_all, one outfit at a time. Kept for the tests that compare the two."""
    for pack in PACKS: registry = costume_poc.extend(registry, root, log, pack=pack)
    return registry
