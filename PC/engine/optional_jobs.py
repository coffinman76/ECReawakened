"""Desktop optional-content jobs, sharing the launcher's existing operation guard."""
import threading
import os
import json
import subprocess

from engine import remote_data, optional_content as content


class LauncherContent:
    def __init__(self, launcher, edition, address):
        self.host, self.edition, self.address = launcher, edition, address
        self.process = None
        self.stop_event = threading.Event()
        self.job = {'running': False, 'operation': '', 'phase': '', 'done': 0, 'total': 0,
                    'bytes': 0, 'total_bytes': 0, 'stopping': False, 'error': None}

    def state(self):
        with self.host._lock:
            job = dict(self.job)
        try:
            local = content.status(self.host._root, self.edition)
        except Exception:
            local = {'supported': True, 'id': content.PACK, 'title': content.TITLE,
                     'installed': False, 'ready': False, 'repair': True,
                     'platforms': [], 'available': False}
        return dict(local, job=job)

    def stop(self):
        with self.host._lock:
            if self.job['running']:
                self.job['stopping'] = True
                self.stop_event.set()
                if self.process is not None and self.process.poll() is None:
                    self.process.terminate()
        return {'ok': True}

    def start(self, operation, value=None):
        if operation not in ('content_check', 'content_install'):
            return {'ok': False, 'error': 'Unknown optional-content action.'}
        try:
            selected = content.definition(value).PACK_ID
        except ValueError:
            return {'ok': False, 'error': 'Unknown optional-content pack.'}
        host = self.host
        def refuse(text):
            host._say(text)
            return {'ok': False, 'error': text}
        with host._lock:
            if host._busy or host._closed:
                return refuse('Wait for the current operation.')
            if not host._data_ready:
                return refuse('Wait for launcher setup to finish.')
            if host._running() or host._port_busy() or host._others():
                return refuse('Stop the server before changing optional content.')
            host._busy = True
            self.stop_event = threading.Event()
            self.job = {'running': True, 'operation': operation, 'pack': selected, 'phase': 'Checking optional content',
                        'done': 0, 'total': 0, 'bytes': 0, 'total_bytes': 0, 'stopping': False, 'error': None}
            try:
                threading.Thread(target=self._work, args=(operation, selected, self.stop_event),
                                 name='optional-content', daemon=True).start()
            except Exception as error:
                host._busy = False
                self.job.update(running=False, error=content.message(error))
                return {'ok': False, 'error': self.job['error']}
        return {'ok': True}

    def _work(self, operation, value, stop):
        process = None
        host = self.host
        try:
            if stop.is_set():
                raise remote_data.Stopped('Stopped.')
            env = dict(host._env)
            env['EC_EDITION'] = self.edition
            env.pop('EC_DATA_SERVER', None)
            address = self.address()
            if address:
                env['EC_DATA_SERVER'] = address
            args = [host._python, '-u', '-m', 'engine.optional_content']
            if value and value != content.PACK:
                args += ['--pack', value]
            args += [operation]
            with host._lock:
                if stop.is_set():
                    raise remote_data.Stopped('Stopped.')
                process = subprocess.Popen(args, cwd=host._root, env=env, stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace',
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
                self.process = process
                host._children.add(process)
            for line in process.stdout:
                try:
                    event=json.loads(line)
                except ValueError:
                    event=None
                if isinstance(event,dict) and isinstance(event.get('optional_progress'),dict):
                    update=event['optional_progress']
                    with host._lock:
                        for key in ('done','total','bytes','total_bytes'):
                            if type(update.get(key)) is int:self.job[key]=update[key]
                        self.job['phase']='Downloading and checking optional content'
                elif line.strip():
                    # The child prints only fixed messages or scrubbed error kinds.
                    host._say(line.rstrip())
            code=process.wait()
            if code:
                text=('Optional-content operation stopped. Any complete installation is kept.' if stop.is_set()
                      else 'Optional content could not be completed. Check the log and try again.')
                with host._lock:self.job['error']=text
                host._say(text)
        except Exception as error:
            text=content.message(error)
            with host._lock:self.job['error']=text
            host._say(text)
        finally:
            try:
                if process is not None:
                    if process.poll() is None:
                        process.terminate()
                        try:
                            process.wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            process.kill()
                            process.wait(timeout=5)
                    process.stdout.close()
            except Exception as error:
                host._say(content.message(error))
            finally:
                with host._lock:
                    if process is not None:
                        host._children.discard(process)
                    self.process = None
                    self.job.update(running=False, stopping=False, phase='')
                    host._busy = False
