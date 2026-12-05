"""Where a server start spends its time, for the log.

A start is timed in named stages with a clock that only goes forward (time.monotonic). The records are kept in
memory and written when the start ends, as one line: the total, each top-level stage, and "other" for the time no
stage covers, so the parts always add up to the total and a stage inside another is never counted twice. With
Detailed logging the stages inside stages (and the per-outfit ones) follow, one line each.

    own = startup_timing.begin('server start')
    with startup_timing.stage('native_lists') as stage:
        ...
        stage.note(lists=1, bytes=12848438, cache='read')
    startup_timing.finish(log, detailed, owner=own)

This module imports nothing of the engine and reads no settings, so it can time the earliest steps; whether
Detailed logging is on is told to it when that is known (set_detailed), or at finish.

Timing never changes what a start does. Outside a start every call here does nothing; a failure in here is
swallowed; an exception passing through a stage is recorded (its type only: never its message, which can hold a
path or an address) and raised on untouched. Stage names and notes are fixed words, counts and sizes: no file
paths, addresses, keys or account data are ever given to it."""
import threading
import time

QUIET_BELOW_MS = 20              # a detail line shorter than this, with no counts and nothing wrong, is not written

_state = threading.local()       # a start runs on one thread; another thread's stages are not this start's


class Stage:
    """One timed stage. Use note() for counts and sizes, outcome() for how it went (kept, rebuilt, skipped...)."""
    __slots__ = ('name', 'depth', 'path', 'began', 'ms', 'result', 'fields')

    def __init__(self, name, depth, path):
        self.name, self.depth, self.path = name, depth, path
        self.began = time.monotonic()
        self.ms = None
        self.result = 'ok'
        self.fields = {}

    def note(self, **fields):
        self.fields.update(fields)
        return self

    def outcome(self, result):
        self.result = str(result)
        return self

    def describe(self, name=None):
        text = f"{name or self.name} {_duration(self.ms)}"
        extra = [f'{key} {_value(key, value)}' for key, value in self.fields.items()]
        if self.result != 'ok':
            extra.insert(0, self.result)
        return text + (f" ({', '.join(extra)})" if extra else '')


class _Nothing:
    """What stage() gives outside a start: the same calls, doing nothing."""
    def __enter__(self): return self
    def __exit__(self, *error): return False
    def note(self, **fields): return self
    def outcome(self, result): return self


_NOTHING = _Nothing()


class _Timed:
    def __init__(self, timing, name, fields):
        self.timing, self.name, self.fields, self.stage = timing, name, fields, None

    def __enter__(self):
        try:
            timing = self.timing
            path = ' > '.join([stage.name for stage in timing.open] + [self.name])
            self.stage = Stage(self.name, len(timing.open), path)
            self.stage.fields.update(self.fields)
            timing.stages.append(self.stage)
            timing.open.append(self.stage)
            return self.stage
        except Exception:
            self.stage = None
            return _NOTHING

    def __exit__(self, kind, error, trace):
        try:
            stage = self.stage
            if stage is not None:
                stage.ms = (time.monotonic() - stage.began) * 1000
                if kind is not None:
                    stage.result = f'failed, {kind.__name__}'
                if stage in self.timing.open:
                    del self.timing.open[self.timing.open.index(stage):]
        except Exception:
            pass
        return False            # the exception, if any, goes on as it was


class Timing:
    def __init__(self, label):
        self.label = label
        self.began = time.monotonic()
        self.stages = []
        self.open = []
        self.detailed = False
        self.notes = {}


def begin(label='server start'):
    """Start timing on this thread unless a start is already being timed here. -> a token for finish(): true for
    the caller that began it, which is the one that ends it."""
    try:
        if getattr(_state, 'timing', None) is not None:
            return False
        _state.timing = Timing(label)
        return True
    except Exception:
        return False


def active():
    return getattr(_state, 'timing', None) is not None


def stage(name, **fields):
    """A context manager timing one stage of the start being timed on this thread; nothing outside a start."""
    timing = getattr(_state, 'timing', None)
    return _Timed(timing, name, fields) if timing is not None else _NOTHING


def note(**fields):
    """Add to the summary line itself (such as which kind of start this is)."""
    timing = getattr(_state, 'timing', None)
    if timing is not None:
        timing.notes.update(fields)


def annotate(**fields):
    """Add counts to the innermost stage that is open (for a step timed by its caller)."""
    timing = getattr(_state, 'timing', None)
    if timing is not None and timing.open:
        timing.open[-1].note(**fields)


def set_detailed(on):
    timing = getattr(_state, 'timing', None)
    if timing is not None:
        timing.detailed = bool(on)


def _duration(ms):
    if ms is None:
        return 'unfinished'
    return f'{ms / 1000:.1f} s' if ms >= 1000 else f'{ms:.0f} ms'


def _value(key, value):
    if key.endswith('bytes') and isinstance(value, (int, float)):
        return f'{value / 1048576:.1f} MB'
    return str(value)


def lines(timing, failed=None, ready='ready'):
    """The summary line, then the detail lines (given whether or not they will be logged)."""
    total = (time.monotonic() - timing.began) * 1000
    top = [stage for stage in timing.stages if stage.depth == 0]
    other = total - sum(stage.ms or 0 for stage in top)
    parts = [stage.describe() for stage in top]
    if other >= 1:
        parts.append(f'other {_duration(other)}')
    notes = ''.join(f', {key} {_value(key, value)}' for key, value in timing.notes.items())
    if failed is not None:
        where = next((stage.path for stage in reversed(timing.stages) if stage.result.startswith('failed')), None)
        head = (f'{timing.label}: failed after {_duration(total)}'
                + (f' in {where}' if where else '') + f' ({type(failed).__name__}){notes}')
    else:
        head = f'{timing.label}: {ready} after {_duration(total)}{notes}'
    summary = f"start-up timing: {head}: {'; '.join(parts) if parts else 'no stages'}"
    # Inner stages that took no time and have nothing to say are left out (an outfit's own step, once its files
    # are known to be verified, is one of twenty such lines otherwise).
    detail = [f'start-up timing detail: {stage.describe(stage.path)}' for stage in timing.stages
              if stage.depth > 0 and ((stage.ms or 0) >= QUIET_BELOW_MS or stage.fields or stage.result != 'ok')]
    return summary, detail


def cancel(owner=True):
    """End the timing this thread began without logging anything."""
    try:
        if owner:
            _state.timing = None
    except Exception:
        pass


def finish(log, detailed=None, failed=None, owner=True, ready='ready'):
    """End the timing this thread began and log it: the summary always, the stages inside stages with Detailed
    logging. Only the caller that began it (owner, begin()'s answer) ends it. failed: the exception a failed start
    ended with (its type is logged, with the stage it was in). Never raises."""
    try:
        if not owner:
            return
        timing = getattr(_state, 'timing', None)
        _state.timing = None
        if timing is None:
            return
        summary, detail = lines(timing, failed, ready)
        (log.warning if failed is not None else log.info)('%s', summary)
        if timing.detailed if detailed is None else detailed:
            for line in detail:
                log.info('%s', line)
    except Exception:
        try: _state.timing = None
        except Exception: pass
