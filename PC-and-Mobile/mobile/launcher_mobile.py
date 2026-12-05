"""Ever Crisis: Reawakened Mobile Edition desktop entry point: launcher.py's window with the phone options
(mobile/ui/mobile.js), and engine processes run with EC_EDITION=mobile (engine/edition.py loads mobile/server.py).
The public launcher.py, tools/ and ui/ are used as they are."""
import ctypes
import logging
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
TITLE = 'Ever Crisis: Reawakened — Mobile Edition'


def main():
    os.chdir(ROOT)
    os.environ['EC_HOME'] = str(ROOT)
    os.environ['EC_EDITION'] = 'mobile'
    sys.path.insert(0, str(ROOT))
    if os.name == 'nt':
        if not ctypes.windll.shell32.IsUserAnAdmin():
            result = ctypes.windll.shell32.ShellExecuteW(
                None, 'runas', sys.executable, subprocess.list2cmdline([str(Path(__file__).resolve())]), str(ROOT), 1)
            if result <= 32:
                ctypes.windll.user32.MessageBoxW(None, 'Administrator access is needed for hosts, certificates and the firewall.', TITLE, 0)
            return
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('ECLocal.Window')
    from tools.launcher_backend import acquire_window
    from mobile.backend_mobile import MobileLauncher
    lock = acquire_window()                              # one window, whichever edition
    if lock is False:
        ctypes.windll.user32.MessageBoxW(None, 'Ever Crisis: Reawakened is already open. Use its existing window.', TITLE, 0)
        return
    import webview
    api = MobileLauncher(ROOT)
    window = webview.create_window(TITLE, str(ROOT / 'ui' / 'index.html'), js_api=api,
                                   width=480, height=860, min_size=(420, 640), text_select=True)
    api._window = window
    window.events.closing += api._close
    script = (Path(__file__).resolve().parent / 'ui' / 'mobile.js').read_text(encoding='utf-8')
    window.events.loaded += lambda: window.run_js(script)     # run_js, not evaluate_js: the page's CSP has no eval
    try:
        webview.start(gui='edgechromium' if os.name == 'nt' else None)
    finally:
        api._close()
        if lock:
            ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(lock))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        (ROOT / 'logs').mkdir(exist_ok=True)
        logging.basicConfig(filename=ROOT / 'logs' / 'launcher.log', level=logging.ERROR)
        logging.exception('Mobile Edition launcher failed')
        message = f'{error}\n\nSee logs/launcher.log.' + (' Install Microsoft Edge WebView2 Runtime if it is missing.' if os.name == 'nt' else '')
        if os.name == 'nt':
            ctypes.windll.user32.MessageBoxW(None, message, f'{TITLE} could not start', 0)
        else:
            print(message, file=sys.stderr)
