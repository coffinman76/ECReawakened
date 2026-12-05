"""The Mobile Edition's launcher: the normal launcher (tools/launcher_backend.py, unchanged) plus the phone options,
the data server box (an address and Save, as the Android app's), the access key fields and the downloads: game data,
the asset lists (phones' and Steam's), one platform's asset files and restored files (mobile/ui/mobile.js). Its engine
processes run with EC_EDITION=mobile, which loads mobile/server.py (see engine/edition.py).

A cdn-key.txt from the old "Load key…" button still works (mobile/cdn.py current); there is no button to load one."""
import os
import subprocess
import sys
import threading
import webbrowser

from engine import data_access
from tools.launcher_backend import Launcher
from engine.optional_jobs import LauncherContent

# The sign-up page the "request access" link opens, as in the Pro launcher (pro/backend_pro.py): its approval email
# gives the access server address and the key. Only the public sign-up page; no data server address is named here.
REQUEST_PAGE = 'https://access.ecreawakened.com/'
# The platforms Download assets offers, as the page names them: the phones this PC serves, and the Steam game it also
# plays (Windows only, as in Pro: files the game's own cache has are skipped).
PLATFORMS = {'android': 'Android', 'ios': 'iPhone & iPad', 'steam': 'Steam'}
PLATFORM = object()                                       # in DOWNLOADS: the picked platform goes here
# kind -> (first line in the log, engine.remote_data's arguments): every asset list the server has (Android, iPhone
# and Steam: this PC also plays the Steam game, which needs its own list), the asset files of one platform at a time
# (each is tens of GB; the download says the size and free space first, and refuses when the drive is too full),
# restored files for every installed asset list, phones' included.
DOWNLOADS = {
    'gamedata': ('Downloading MasterData and LocalizeText from the data server…', ['gamedata']),
    'index': ('Downloading the asset lists (Android, iPhone and Steam) from the data server…', ['index']),
    'assets': ('Downloading the {platform} asset files this PC lacks from the data server…', ['assets', PLATFORM]),
    'restored': ('Downloading restored files from the data server…', ['restored']),
}


class MobileLauncher(Launcher):
    def __init__(self, root):
        super().__init__(root)
        self._content = LauncherContent(self, 'mobile', lambda: self._phone.get('cdn_host', ''))
        self._env['EC_EDITION'] = 'mobile'
        self._phone = {'cdn_host': '', 'cdn_source': ''}
        self._access_check = {'state': 'idle', 'message': ''}   # the last Save's sign-in check (never the token)
        self._access_generation = 0
        self._download_job = None                        # (kind, process) of the running download (DOWNLOADS)

    def initialize(self):
        result = super().initialize()
        try:
            self._phone = self._command('phone-settings')
        except Exception as error:
            self._say(error)
        return result

    def action(self, name, value=None):
        if name == 'content_stop':
            return self._content.stop()
        if name in ('content_check', 'content_install'):
            return self._content.start(name, value)
        if self._content.job['running']:
            if name in ('pro_stop', 'mobile_restored', 'mobile_download') and (name == 'pro_stop' or value is False):
                return self._content.stop()
            return {'ok': False, 'error': 'Wait for optional content to finish, or stop it first.'}

        if name == 'mobile_request_access':
            webbrowser.open(REQUEST_PAGE)
            return {'ok': True}
        if name == 'mobile_restored':                    # Download restored files (True) or its Stop (False)
            return self._download('restored') if value is not False else self._stop_download()
        if name == 'mobile_download':                    # {'kind': a DOWNLOADS key, 'platform': android|ios}, or False
            if value is False:
                return self._stop_download()
            value = value if isinstance(value, dict) else {}
            return self._download(value.get('kind'), value.get('platform'))
        if name not in ('cdn_host', 'mobile_access'):
            return super().action(name, value)
        with self._lock:
            if self._busy:
                return {'ok': False, 'error': 'Wait for the current operation.'}
            self._busy = True
        try:
            if name == 'mobile_access':
                self._save_access(value)
            else:
                self._phone = self._command('phone-settings', '--cdn-host', str(value or ''))
                host = self._phone.get('cdn_host')
                if not host:
                    self._say('No data server: phones get only the files this PC has.')
                else:
                    self._say('Data server saved: phones get files this PC lacks from it.')
            if name != 'mobile_access' and data_access.load(self._root):
                self._say('The saved access key is used in its place.')
            if self._running():
                self._say('Stop and Start the server to use it.')
            return {'ok': True}
        except (data_access.AccessError, OSError) as error:
            self._say(data_access.scrub(error))
            return {'ok': False, 'error': data_access.scrub(error)}
        except Exception as error:
            self._say(error)
            return {'ok': False, 'error': str(error)}
        finally:
            self._busy = False

    def _save_access(self, value):
        """Save {'server', 'key', 'region'} in data-access.json (an empty key keeps the saved one; server '' forgets
        both), then sign in once to check the key. The server signs in for itself when it starts (mobile/server.py).
        The region (Edition: gl or jp, as in Pro) is the game data Download game data gets, so downloading it is how
        the edition changes; the server and the other downloads use the installed game data's edition. Without a
        region: the installed one."""
        value = value if isinstance(value, dict) else {}
        region = value.get('region') if value.get('region') in data_access.REGIONS \
            else data_access.installed_region(self._root)
        saved = data_access.save(self._root, str(value.get('server') or '').strip(),
                                 str(value.get('key') or '').strip() or None, region)
        with self._lock:                 # only once saved: a refused change leaves the running check's answer to land
            self._access_generation += 1
            generation = self._access_generation
        if not saved:
            self._access_check = {'state': 'idle', 'message': ''}
            self._say('Access server and key removed.')
            return
        self._access_check = {'state': 'signing_in', 'message': 'Signing in…'}
        self._say('Access key saved: signing in to check it.')
        threading.Thread(target=self._check_access, args=(saved, generation), daemon=True).start()

    def _check_access(self, saved, generation):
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

    def _download(self, kind, platform=None):
        """One of DOWNLOADS (engine/remote_data.py), from the access key's data server or else the address above, as a
        child process with the server stopped. Its output goes to the launcher log; the busy flag stays set until it
        ends, so nothing else starts meanwhile. After game data, the page uses the new files as Find MasterData would."""
        if kind not in DOWNLOADS:
            return {'ok': False, 'error': 'Unknown download'}
        if kind == 'assets' and (platform not in PLATFORMS or (platform == 'steam' and sys.platform != 'win32')):
            return {'ok': False, 'error': 'Pick Android, iPhone & iPad or Steam.'}
        with self._lock:
            if self._busy:
                return {'ok': False, 'error': 'Wait for the current operation.'}
            self._busy = True
        try:
            if not self._data_ready:
                raise ValueError('Wait for launcher setup to finish.')
            if self._running() or self._port_busy() or self._others():
                raise ValueError('Stop the server first: it reads these files, and puts them in place when it starts.')
            env = dict(self._env)
            env.pop('EC_DATA_SERVER', None)
            if data_access.load(self._root):
                source = ['--access']
            elif self._phone.get('cdn_host'):
                source = []
                env['EC_DATA_SERVER'] = self._phone['cdn_host']    # in its environment: never on a command line
            else:
                raise ValueError('Enter a data server address or save an access key first.')
            first, arguments = DOWNLOADS[kind]
            arguments = [platform if part is PLATFORM else part for part in arguments]
            game = (self._steam.copy() or self._steam.install()) if platform == 'steam' else None
            if game:
                arguments += ['--game', str(game)]           # as Pro: files the game's own cache has are skipped
            self._say(first.format(platform=PLATFORMS.get(platform, '')))
            process = subprocess.Popen([self._python, '-u', '-m', 'engine.remote_data', *source, *arguments],
                                       cwd=self._root, env=env, stdout=subprocess.PIPE,
                                       stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace',
                                       creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
            with self._lock:
                self._children.add(process)
                self._download_job = (kind, process)
            threading.Thread(target=self._follow_download, args=(kind, process), daemon=True).start()
            return {'ok': True}
        except Exception as error:
            self._busy = False
            self._say(data_access.scrub(error))
            return {'ok': False, 'error': data_access.scrub(error)}

    def _follow_download(self, kind, process):
        try:
            for line in process.stdout:
                if line.strip():
                    self._say(line.rstrip())
            code = process.wait()
            stopped = getattr(process, 'stopped_by_player', False)
            if stopped:
                self._say('Stopped. Files finished so far are kept; download again to continue.')
            elif code:
                self._say(f'Finished with errors (code {code}). Download again to retry.')
            if kind == 'gamedata' and not code and not stopped:
                self._prepare_client_data()              # use the new files at once, as Pro does
                self._load_seasons()
        except Exception as error:
            self._say(error)
        finally:
            with self._lock:
                self._children.discard(process)
                self._download_job = None
                self._busy = False

    def _stop_download(self):
        with self._lock:
            job = self._download_job
        if job is not None and job[1].poll() is None:
            job[1].stopped_by_player = True
            job[1].terminate()
            self._say('Stopping…')
        return {'ok': True}

    def status(self, after=0):
        result = super().status(after)
        if 'error' not in result:
            saved = data_access.load(self._root)
            installed = data_access.installed_region(self._root)
            access = {'server': saved.get('server', ''), 'key_saved': bool(saved),
                      'region': saved.get('region') or installed or 'gl',     # before a key is saved: the installed one
                      'installed_region': installed,
                      **(self._access_check if saved else {'state': 'idle', 'message': ''})}
            with self._lock:                             # once: the download's end can clear it meanwhile
                job = self._download_job
            kind = job[0] if job else None
            result['phone'] = {**self._phone, 'access': access, 'download_job': kind,
                               'restored_job': kind == 'restored'}
            result['edition'] = 'mobile'
            result['optional_content'] = self._content.state()
        return result
