"""Explicit local environment V3: align actor/scorer src-layout imports.

This runner instrumentation must never enter submission/actor archives. It only
wraps the local subprocess backend; it does not alter repository files, test
expectations, dependency versions, TLS checks, or command timeouts. Docker is
untouched. Previous evaluations retain their original environment identity.
"""
import functools
import hashlib
import inspect

ENVIRONMENT_ID = 'subprocess_source_layout_v3_actor_and_scorer'
PREFIX = ('_gemma_original_dir="$PWD"; '
          'if cd /workspace; then '
          'if [ -d src ]; then '
          'export PYTHONPATH="$PWD/src:$PWD${PYTHONPATH:+:$PYTHONPATH}"; '
          'fi; fi; cd "$_gemma_original_dir"; ')


def wrap_backend(backend):
    """Return a restore function and identity; reject unsupported backend APIs."""
    if getattr(backend, '_gemma_source_layout_v3', False):
        raise RuntimeError('Source-layout environment already installed')
    original = backend.exec
    signature = inspect.signature(original)
    key = next((name for name in ('command', 'cmd') if name in signature.parameters), None)
    if key is None or inspect.iscoroutinefunction(original):
        raise RuntimeError(f'Unsupported subprocess exec signature: {signature}')

    @functools.wraps(original)
    def execute(self, *args, **kwargs):
        bound = signature.bind(self, *args, **kwargs)
        command = bound.arguments.get(key)
        if not isinstance(command, str):
            raise TypeError('Expected a shell command string')
        bound.arguments[key] = PREFIX + command
        return original(*bound.args, **bound.kwargs)

    backend.exec = execute
    backend._gemma_source_layout_v3 = True

    def restore():
        if backend.exec is not execute:
            raise RuntimeError('Backend changed after instrumentation; refusing to overwrite it')
        backend.exec = original
        del backend._gemma_source_layout_v3

    return restore, {'environment':ENVIRONMENT_ID, 'backend':backend.__name__,
                     'exec_signature':str(signature),
                     'prefix_sha256':hashlib.sha256(PREFIX.encode()).hexdigest(),
                     'scope':'local actor and scorer subprocess calls only; no hidden Docker equivalence'}


def install():
    from swegemma.sandbox.subprocess import SubprocessManager
    return wrap_backend(SubprocessManager)
