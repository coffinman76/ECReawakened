"""The window's gameplay options, shared by every launcher (desktop ECR, Pro and Mobile in tools/launcher_backend.py,
and the Android app in engine/android_runtime.py): the season pass, guild battle and chocobo farm visitor menus and the
ECR Rebalancing box with its groups and options, and the Detailed logging box (engine/net.py detailed_logging). All of them are kept in game.json and read by the engine when the
server starts (engine/seasons.py, engine/masterdata_patches.py), so none can change while it runs. The new-version
notice's two choices (ANYTIME: its off switch and Dismiss, engine/update_check.py) are kept there too but never touch
the server, so they work while it runs.

No Steam, desktop or phone code here: a launcher hands over the object that holds game.json (its .state dict and
.save()) and says whether its server is running."""
import json
from pathlib import Path

STOPPED_FIRST = {
    'season': 'Stop the server before changing the season pass.',
    'guild_battle': 'Stop the server before changing the guild battle.',
    'farm_visitor': 'Stop the server before changing the chocobo farm visitor.',
    'rebalancing': 'Stop the server before changing ECR Rebalancing.',
    'rebalancing_group': 'Stop the server before changing an ECR Rebalancing group.',
    'rebalancing_choice': 'Stop the server before changing an ECR Rebalancing option.',
    'detailed_logging': 'Stop the server before changing Detailed logging.',
    'startup_test': 'Stop the server before changing the start-up test.',
}
ANYTIME = ('update_check', 'update_dismiss')
NAMES = tuple(STOPPED_FIRST) + ANYTIME


class GameFile:
    """game.json on its own, for a launcher without the desktop's Steam object (which keeps the same file)."""
    def __init__(self, root):
        self.root = Path(root)
        try:
            self.state = json.loads((self.root / 'game.json').read_text(encoding='utf-8-sig'))
        except (OSError, ValueError):
            self.state = {}
        if not isinstance(self.state, dict):
            self.state = {}

    def save(self):
        temporary = self.root / 'game.json.tmp'
        temporary.write_text(json.dumps(self.state, indent=2), encoding='utf-8')
        temporary.replace(self.root / 'game.json')


def region(root):
    """The edition the installed game data is for: "jp" (the Japan edition, whose text is Japanese) or "gl" (global,
    also when no game data is installed yet). Read from the data itself (engine/client_ingest.py installed_language),
    so it can't disagree with what the server serves."""
    from engine.client_ingest import installed_language
    return 'jp' if installed_language(root) == 'ja' else 'gl'


class GameplayOptions:
    def __init__(self, root, store):
        self._root = Path(root)
        self._store = store            # .state (game.json as a dict) and .save()
        self.seasons = []
        self.guild_battles = []
        self.farm_visitors = []
        self._rebalancing = None

    @property
    def _state(self):
        return self._store.state

    def load_lists(self, listing):
        """The old season passes, guild battles and farm visitors the menus offer: engine.cli seasons' output, or {}
        while the game data isn't ready."""
        listing = listing or {}
        self.seasons, self.guild_battles = listing.get('seasons', []), listing.get('guild_battles', [])
        self.farm_visitors = listing.get('farm_visitors', [])

    def change(self, name, value, running):
        """Apply one of NAMES and save game.json. Raises ValueError for a value the menus don't offer, or while the
        server runs."""
        if name in ANYTIME:
            self._update_choice(name, value)
            return
        if name not in STOPPED_FIRST:
            raise ValueError('Unknown launcher action')
        if running:
            raise ValueError(STOPPED_FIRST[name])
        state = self._state
        if name in ('season', 'guild_battle', 'farm_visitor'):
            offered, key, unknown = {'season': (self.seasons, 'season_pass', 'Unknown season'),
                                     'guild_battle': (self.guild_battles, 'guild_battle', 'Unknown guild battle'),
                                     'farm_visitor': (self.farm_visitors, 'farm_visitor', 'Unknown farm visitor')}[name]
            if str(value) not in ['0'] + [str(item['id']) for item in offered]:
                raise ValueError(unknown)
            state[key] = str(value) if str(value) != '0' else ''
        elif name == 'detailed_logging':
            if not isinstance(value, bool):
                raise ValueError('Detailed logging must be on or off.')
            state['detailed_logging'] = value
        elif name == 'startup_test':
            if value not in ('', 'none', 'ec', 'limit', 'tables', 'ec_tables'):
                raise ValueError('Unknown start-up test')
            state['startup_test'] = value
        elif name == 'rebalancing':
            state['ecr_rebalancing'] = value is True
            if value is True:      # what the box's info lists is what they opted into: nothing is new yet
                self._seen(self._active())
        elif name == 'rebalancing_group':
            group, on = (value or [None, None])[:2]
            if group not in [g['id'] for g in self.rebalancing_list()['groups']] or not isinstance(on, bool):
                raise ValueError('Unknown ECR Rebalancing group')
            groups = dict(state.get('ecr_rebalancing_groups') or {})
            groups[group] = on
            state['ecr_rebalancing_groups'] = groups
            if on:
                self._seen([c for c in self.rebalancing_list()['changes'] if c['group'] == group])
        else:
            change, picked = (value or [None, None])[:2]
            choice = next((c['choice'] for c in self.rebalancing_list()['changes']
                           if c['id'] == change and 'choice' in c), None)
            if not choice or str(picked) not in [str(v) for v, _ in choice['options']]:
                raise ValueError('Unknown ECR Rebalancing option')
            choices = dict(state.get('ecr_rebalancing_choices') or {})
            choices[change] = next(v for v, _ in choice['options'] if str(v) == str(picked))
            state['ecr_rebalancing_choices'] = choices
        self._store.save()

    def _update_choice(self, name, value):
        from engine import update_check
        if name == 'update_check':
            if not isinstance(value, bool):
                raise ValueError('Check for new versions must be on or off.')
            self._state['update_check'] = value
        else:
            if not update_check.parse(value):
                raise ValueError('Unknown version')
            self._state['update_dismissed'] = str(value)
        self._store.save()

    def rebalancing_list(self):
        """The ECR Rebalancing groups and changes ({groups, changes}, engine/masterdata_patches.py), empty if
        unreadable. Read once: the window polls status every second."""
        if self._rebalancing is None:
            from engine import masterdata_patches
            try:
                self._rebalancing = masterdata_patches.rebalancing_list(self._root)
            except (OSError, ValueError):
                self._rebalancing = {'groups': [], 'changes': []}
        return self._rebalancing

    def _group_on(self, group):
        """A group is on unless game.json "ecr_rebalancing_groups" turns it off; a group added later starts on."""
        return (self._state.get('ecr_rebalancing_groups') or {}).get(group) is not False

    def _active(self):
        return [c for c in self.rebalancing_list()['changes'] if self._group_on(c['group'])]

    def _seen(self, changes):
        seen = set(self._state.get('ecr_rebalancing_seen') or [])
        self._state['ecr_rebalancing_seen'] = sorted(seen | {c['id'] for c in changes})

    def rebalancing_state(self):
        listing = self.rebalancing_list()
        picked = self._state.get('ecr_rebalancing_choices') or {}
        groups = []
        for group in listing['groups']:          # only groups with changes are shown
            changes = [c for c in listing['changes'] if c['group'] == group['id']]
            if changes:
                groups.append({'id': group['id'], 'name': group['name'], 'on': self._group_on(group['id']),
                               'changes': [{'name': c['name'], 'text': c['text']} for c in changes],
                               'choices': [{'id': c['id'], 'label': c['choice']['label'],
                                            'options': [[str(v), label] for v, label in c['choice']['options']],
                                            'value': str(picked.get(c['id'], c['choice']['default']))}
                                           for c in changes if 'choice' in c]})
        return {'on': self._state.get('ecr_rebalancing') is True, 'groups': groups}

    def rebalancing_news(self, say):
        """With the box ticked, name the changes of its groups that are on added since the player last started the
        server, once."""
        if self._state.get('ecr_rebalancing') is not True:
            return
        names = {g['id']: g['name'] for g in self.rebalancing_list()['groups']}
        active = self._active()
        seen = set(self._state.get('ecr_rebalancing_seen') or [])
        new = [c for c in active if c['id'] not in seen]
        if new:
            say('ECR Rebalancing: new since you last played: '
                + '; '.join(f"{names[c['group']]}, {c['name']}: {c['text']}" for c in new))
            self._seen(active)
            self._store.save()

    def _update(self):
        """The new-version notice (engine/update_check.py poll), or None. Never lets a failure reach the page."""
        try:
            from engine import update_check
            return update_check.poll(self._root, self._state)
        except Exception:
            return None

    def status(self):
        """The menus' entries and picks as the window's status carries them."""
        state = self._state
        return {'seasons': self.seasons, 'season': str(state.get('season_pass') or '0'),
                'guild_battles': self.guild_battles, 'guild_battle': str(state.get('guild_battle') or '0'),
                'farm_visitors': self.farm_visitors, 'farm_visitor': str(state.get('farm_visitor') or '0'),
                'rebalancing': self.rebalancing_state(), 'region': region(self._root),
                'detailed_logging': state.get('detailed_logging') is True,
                'update_check': state.get('update_check') is not False, 'update': self._update(),
                'startup_test': state.get('startup_test') if state.get('startup_test') in ('none', 'ec', 'limit', 'tables', 'ec_tables') else ''}
