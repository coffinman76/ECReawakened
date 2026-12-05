"""What a log needs to say about where it came from, and what to keep when something goes wrong. Every edition (ECR,
Pro, Mobile, the Mac app and the Android app) logs header() as its server starts (engine/net.py start), and installs
the crash hooks there. Nothing here is sent anywhere: it goes in the log a player may choose to send.

Two rules, because players share these logs and the hooks run with Detailed logging off too:
- No error text, ever. An exception's message can hold a key, a signed address, a host or a local path, so a crash
  is logged as the error's kind and where in the code it happened (file name, line, function): never str(error),
  never a source line, never a full path.
- Diagnostics are optional. Nothing here may stop a server start or change how an error is handled: every entry
  point contains its own failures, and the crash hooks always hand over to the handler that was there before.

header() names the build, the device and the start's settings: no serial number, account, key or server address."""
import logging
import mmap
import platform
import shutil
import sys
import threading

log = logging.getLogger('diag')
FRAMES = 12                   # code locations kept per error or per thread, the innermost ones
CHAIN = 3                     # errors followed through "caused by"
THREADS = 40                  # threads in one thread_stacks() picture
STACKS_LIMIT = 16 << 10       # its characters at most; all three are enforced while collecting, not after


def build():
    """'v0.3.6' (a release), 'dev-<commit>' (a CI branch build) or 'local build' (a build CI didn't make, or a
    checkout): what CI stamped in engine/version.json (engine/update_check.py)."""
    try:
        from engine import update_check
        return update_check.current_version() or 'local build'
    except Exception:
        return 'unknown'


def device():
    """The device and system in a few words: on Android its maker, model, Android version and API level (Python
    3.13's platform.android_ver), elsewhere the system and processor."""
    try:
        android = getattr(platform, 'android_ver', None)
        if android is not None and hasattr(sys, 'getandroidapilevel'):
            try:
                info = android()
                return f'{info.manufacturer} {info.model}, Android {info.release} (API {info.api_level})'
            except Exception:
                pass
        if hasattr(sys, 'getandroidapilevel'):           # an older Python on Android
            return f'Android (API {sys.getandroidapilevel()})'
        return f'{platform.system()} {platform.release()} ({platform.machine() or "?"})'
    except Exception:
        return 'unknown device'


def free_space(folder):
    try:
        return f'{shutil.disk_usage(folder).free / 1024 ** 3:.1f} GB free'
    except Exception:
        return 'free space unknown'


def system_memory():
    """The device's memory as Linux and Android report it (/proc/meminfo): 'device memory 812 of 3604 MB available',
    with ', swap 950 of 4096 MB free' where there is swap. '' where it can't be read (Windows, a Mac). "Available" is
    what a new program could get without the system reclaiming from others: the figure that says a phone is short."""
    try:
        fields = {}
        with open('/proc/meminfo', encoding='ascii', errors='replace') as source:
            for line in source:
                name, _, rest = line.partition(':')
                if name in ('MemTotal', 'MemAvailable', 'SwapTotal', 'SwapFree'):
                    fields[name] = int(rest.split()[0]) // 1024
        text = f"device memory {fields['MemAvailable']} of {fields['MemTotal']} MB available"
        if fields.get('SwapTotal'):
            text += f", swap {fields.get('SwapFree', 0)} of {fields['SwapTotal']} MB free"
        return text
    except Exception:
        return ''


def _part(read):
    try:
        return read()
    except Exception:
        return '?'


def header(home, edition, detailed, mode):
    """One line for the top of each server start. Never raises: a part that can't be read is '?'."""
    try:
        memory = system_memory()
        return (f'ECR {build()} ({edition or "ECR"} edition) on {device()}; '
                f'memory pages {_part(lambda: mmap.PAGESIZE // 1024)} KB; {memory + "; " if memory else ""}'
                f'Python {_part(platform.python_version)}; '
                f'{free_space(home)} of storage; detailed logging {"on" if detailed else "off"}; start-up {mode or "no limit"}')
    except Exception as error:
        return f'ECR start (its details could not be read: {type(error).__name__})'


def log_header(home, edition, detailed, mode):
    """Log header(); a logging failure stays here (the server start goes on)."""
    try:
        log.info('%s', header(home, edition, detailed, mode))
    except Exception:
        pass


# ---- where in the code, without any text from the error or the machine -------------------------------------------

def _place(code, line):
    """'engine/net.py:123 handle': the file's last two folders at most, never the path to them."""
    parts = str(code.co_filename).replace('\\', '/').split('/')
    return f'{"/".join(parts[-2:])}:{line} {code.co_name}'


def _traceback_places(trace, limit=FRAMES):
    """The innermost `limit` places of a traceback, walked without formatting the rest."""
    places = []
    while trace is not None:
        places.append((trace.tb_frame.f_code, trace.tb_lineno))
        if len(places) > limit:
            del places[0]
        trace = trace.tb_next
    return [_place(code, line) for code, line in places]


def describe(kind, value, trace):
    """An uncaught error for the log: its kind and code places, and the kinds and places of what caused it. No
    message text (see the module's rules)."""
    parts = []
    seen = 0
    while kind is not None and seen < CHAIN:
        places = _traceback_places(trace)
        parts.append(f'{kind.__name__} at ' + (' < '.join(reversed(places)) if places else 'an unknown place'))
        cause = getattr(value, '__cause__', None) or getattr(value, '__context__', None)
        if cause is None:
            break
        kind, value, trace = type(cause), cause, cause.__traceback__
        seen += 1
    return '; caused by '.join(parts)


_installed = False
_install_lock = threading.Lock()


def install_crash_hooks():
    """Uncaught errors, in any thread, go in the log (describe) before Python's own handling, which always still
    runs: the earlier handler is called in a finally, whatever the logging did. Once per process."""
    global _installed
    with _install_lock:
        if _installed:
            return
        _installed = True
        previous_thread, previous_main = threading.excepthook, sys.excepthook

        def thread_hook(args):
            try:
                if args.exc_type is not SystemExit:
                    name = str(args.thread.name)[:60] if args.thread is not None else '?'
                    log.error('Uncaught error in thread %s: %s', name,
                              describe(args.exc_type, args.exc_value, args.exc_traceback))
            except Exception:
                pass
            finally:
                previous_thread(args)

        def main_hook(kind, value, trace):
            try:
                if not issubclass(kind, KeyboardInterrupt):
                    log.error('Uncaught error: %s', describe(kind, value, trace))
            except Exception:
                pass
            finally:
                previous_main(kind, value, trace)
        threading.excepthook, sys.excepthook = thread_hook, main_hook


def thread_stacks():
    """Where every thread is now, for a hang (Detailed logging logs it when an Android Stop times out). Plain
    Python, no signal handling, so it is safe inside the Android app. At most THREADS threads, FRAMES places each and
    STACKS_LIMIT characters, counted as they are collected: a phone short of memory is not asked for more."""
    try:
        names = {thread.ident: thread.name for thread in threading.enumerate()}
        frames = sys._current_frames()
        lines, size, shown = [], 0, 0
        for ident, frame in frames.items():
            if shown >= THREADS or size >= STACKS_LIMIT:
                break
            places = []
            while frame is not None and len(places) < FRAMES:
                places.append(_place(frame.f_code, frame.f_lineno))
                frame = frame.f_back
            line = f'{str(names.get(ident, ident))[:60]}: ' + ' < '.join(places)
            line = line[:STACKS_LIMIT - size]
            lines.append(line)
            size += len(line) + 1
            shown += 1
        if shown < len(frames):
            lines.append(f'… and {len(frames) - shown} more threads')
        return '\n'.join(lines)
    except Exception as error:
        return f'(thread places could not be read: {type(error).__name__})'
