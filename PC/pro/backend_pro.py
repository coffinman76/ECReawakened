"""Reawakened Pro: the normal launcher (tools/launcher_backend.py, unchanged) plus the buttons the public build dropped:
check the Steam asset files and the MasterData and LocalizeText offline, and download what is missing, and the restored
files (engine/restored.py), from the data server the player names (engine/remote_data.py; the address is kept in
data-server.txt, never in a release), or from the one an access server signs for the player's access key
(engine/data_access.py; kept in data-access.json, used in place of the address once saved). Each runs one of this
folder's scripts as a child process with the server stopped (while it runs, the game's addresses point at this PC), its
output going to the launcher log, and Stop ends it.
"""
import os
from pathlib import Path
import subprocess
import threading
import webbrowser

from engine import data_access, remote_data
from tools.launcher_backend import Launcher
from engine.optional_jobs import LauncherContent

PRO = Path(__file__).resolve().parent
# The sign-up page the "request access" link opens: EC Reawakened's own access server. Its approval email gives the
# access server address and the key, so a player needn't know either first. (Only the public sign-up page; no data
# server address is ever named here.)
REQUEST_PAGE = 'https://access.ecreawakened.com/'
# action -> (first line in the log, script and arguments, pass the game folder as --game)
JOBS = {
    'pro_check_assets': ('Checking Steam asset files…', ['assets.py', 'steam', '--check'], True),
    'pro_download_assets': ('Downloading missing Steam asset files from the data server…',
                            ['data_server.py', 'assets', 'steam'], True),
    'pro_check_masterdata': ('Checking MasterData and LocalizeText…', ['masterdata_download.py', '--check'], False),
    'pro_download_masterdata': ('Downloading MasterData and LocalizeText from the data server…',
                                ['data_server.py', 'gamedata'], False),
    # Files the publisher pulled, into gameassets/restored for every installed asset list (engine/restored.py).
    'pro_download_restored': ('Downloading restored files from the data server…',
                              ['data_server.py', 'restored'], False),
}


class ProLauncher(Launcher):
    def __init__(self, root):
        super().__init__(root)
        self._content = LauncherContent(self, '', lambda: remote_data.saved_address(self._root))
        self._job = None                                 # (action, process) while a script runs
        self._access_check = {'state': 'idle', 'message': ''}   # the last Save's sign-in check (never the token)
        self._access_generation = 0

    def action(self, name, value=None):
        if name == 'content_stop':
            return self._content.stop()
        if name in ('content_check', 'content_install'):
            return self._content.start(name, value)
        if self._content.job['running']:
            if name in ('pro_stop', 'mobile_restored', 'mobile_download') and (name == 'pro_stop' or value is False):
                return self._content.stop()
            return {'ok': False, 'error': 'Wait for optional content to finish, or stop it first.'}

        if name == 'pro_stop':
            return self._pro_stop()
        if name == 'pro_data_server':
            return self._pro_data_server(value)
        if name == 'pro_access':
            return self._pro_access(value)
        if name == 'pro_request_access':
            return self._pro_request_access(value)
        if name not in JOBS:
            return super().action(name, value)
        with self._lock:
            if self._busy:
                return {'ok': False, 'error': 'Wait for the current operation.'}
            self._busy = True
        try:
            if not self._data_ready:
                raise ValueError('Wait for launcher setup to finish.')
            if self._running() or self._port_busy() or self._others():
                raise ValueError("Stop the server first: while it runs, the game's addresses point at this PC.")
            first, script, with_game = JOBS[name]
            args = [self._python, '-u', str(PRO / script[0]), *script[1:]]
            folder = self._steam.copy() or self._steam.install()
            if with_game and folder:
                args += ['--game', str(folder)]
            self._say(first)
            process = subprocess.Popen(args, cwd=self._root, env=self._env, stdout=subprocess.PIPE,
                                       stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace',
                                       creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
            with self._lock:
                self._children.add(process)
                self._job = (name, process)
            threading.Thread(target=self._pro_follow, args=(name, process), daemon=True).start()
            return {'ok': True}
        except Exception as error:
            self._busy = False
            self._say(error)
            return {'ok': False, 'error': str(error)}

    def _pro_follow(self, name, process):
        """Relay the script's output; after a MasterData download, use the new files as Find MasterData would."""
        stopped = False
        try:
            for line in process.stdout:
                if line.strip():
                    self._say(line.rstrip())
            code = process.wait()
            stopped = getattr(process, 'pro_stopped', False)
            if stopped:
                self._say('Stopped. Files finished so far are kept; run it again to continue.')
            elif code and name.startswith('pro_download'):
                self._say(f'Finished with errors (code {code}). Run it again to retry.')
            if name == 'pro_download_masterdata' and not code and not stopped:
                self._prepare_client_data()
                self._load_seasons()
        except Exception as error:
            self._say(error)
        finally:
            with self._lock:
                self._children.discard(process)
                self._job = None
                self._busy = False

    def _pro_data_server(self, value):
        """Save the data server address (data-server.txt beside launcher.py); '' forgets it."""
        try:
            address = remote_data.save_address(self._root, value if isinstance(value, str) else '')
            self._say('Data server saved.' if address else 'No data server: the downloads need one.')
            return {'ok': True, 'address': address}
        except (ValueError, OSError) as error:
            self._say(error)
            return {'ok': False, 'error': str(error)}

    def _pro_access(self, value):
        """Save {'server', 'key', 'region'} in data-access.json (an empty key keeps the saved one; server '' forgets
        both), then sign in once to check the key. The downloads sign in for themselves (each is its own process)."""
        value = value if isinstance(value, dict) else {}
        with self._lock:
            if self._job:
                return {'ok': False, 'error': 'Wait for the current download to finish, or stop it.'}
            self._access_generation += 1
            generation = self._access_generation
        try:
            saved = data_access.save(self._root, str(value.get('server') or '').strip(),
                                     str(value.get('key') or '').strip() or None, value.get('region'))
        except (data_access.AccessError, OSError) as error:
            self._say(data_access.scrub(error))
            return {'ok': False, 'error': data_access.scrub(error)}
        if not saved:
            self._access_check = {'state': 'idle', 'message': ''}
            self._say('Access server and key removed.')
            return {'ok': True}
        self._access_check = {'state': 'signing_in', 'message': 'Signing in…'}
        self._say('Access key saved: signing in to check it.')
        threading.Thread(target=self._pro_check_access, args=(saved, generation), daemon=True).start()
        return {'ok': True}

    def _pro_check_access(self, saved, generation):
        access = data_access.Access(saved['server'], saved['key'])
        try:
            access.bases(wait=data_access.CALL_DEADLINE + 2)
        except data_access.AccessError:
            pass
        state = access.state()
        access.forget()                                  # no renewals from this window: it only checks the key
        check = {'state': state['state'], 'message': data_access.scrub(state['message'])}
        with self._lock:
            if generation != self._access_generation:
                return                                   # saved again meanwhile
            self._access_check = check
        self._say(check['message'] or 'The access server did not answer in time.')

    def _pro_request_access(self, value=None):
        """Open EC Reawakened's access sign-up page in the browser, whatever is typed in the Access server box."""
        webbrowser.open(REQUEST_PAGE)
        return {'ok': True}

    def _pro_stop(self):
        with self._lock:
            job = self._job
        if job and job[1].poll() is None:
            job[1].pro_stopped = True
            job[1].terminate()
            self._say('Stopping…')
        return {'ok': True}

    def pro_state(self):
        """What the Pro buttons need: the running script, whether one may start, the data server address and the
        access fields (never the key itself)."""
        with self._lock:
            job = self._job[0] if self._job else None
            check = dict(self._access_check)
        saved = data_access.load(self._root)
        installed = data_access.installed_region(self._root)
        access = {'server': saved.get('server', ''), 'key_saved': bool(saved),
                  'region': saved.get('region') or installed or 'gl',     # before a key is saved: the installed one
                  'installed_region': installed, **check}
        return {'job': job, 'free': self._data_ready and not self._busy and not self._running(),
                'data_server': remote_data.saved_address(self._root), 'access': access}


    def status(self, after=0):
        result = super().status(after)
        if 'error' not in result:
            result['optional_content'] = self._content.state()
        return result
