"""Check ADK/LiteLLM's actual HTTP settings against a local mock provider.

No model is loaded. The only prompt is an own synthetic 'Return OK' message.
Never interpret this transport check as a coding-agent benchmark result.
"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading
import time


def summarize_wire_contrast(rows):
    """Only completed, one-request observations can authorize the GPU pair."""
    selected = {}
    for budget in (2048, 512):
        matches = [row for row in rows if row.get('declared_thinking_budget') == budget]
        if len(matches) != 1 or matches[0].get('status') != 'completed':
            return {'wire_mapping_verified': False, 'reason': 'missing_or_failed_arm'}
        requests = matches[0].get('wire_requests', [])
        if len(requests) != 1:
            return {'wire_mapping_verified': False, 'reason': 'unexpected_request_count'}
        selected[budget] = requests[0]
    a, b = selected[2048], selected[512]
    differing = sorted(key for key in set(a) | set(b) if a.get(key) != b.get(key))
    def budget_paths(value, target, prefix=()):
        if isinstance(value, dict):
            return {path for key, child in value.items()
                    for path in budget_paths(child, target, prefix + (str(key),))}
        if isinstance(value, list):
            return {path for index, child in enumerate(value)
                    for path in budget_paths(child, target, prefix + (str(index),))}
        if type(value) is int and value == target and any('think' in key.lower() for key in prefix):
            return {prefix}
        return set()

    matched = sorted(budget_paths(a, 2048) & budget_paths(b, 512))

    def changed_paths(left, right, prefix=()):
        if isinstance(left, dict) and isinstance(right, dict):
            paths = set()
            for key in set(left) | set(right):
                path = prefix + (str(key),)
                if key not in left or key not in right:
                    paths.add(path)
                else:
                    paths.update(changed_paths(left[key], right[key], path))
            return paths
        return set() if left == right and type(left) is type(right) else {prefix}

    changes = changed_paths(a, b)
    verified = bool(matched) and changes == set(matched)
    return {'wire_mapping_verified': verified,
            'reason': 'numeric_thinking_budget_forwarded' if verified else
                      ('identical_requests' if not differing else 'unverified_parameter_mapping'),
            'changed_paths': ['.'.join(path) for path in sorted(changes)],
            'budget_paths': ['.'.join(path) for path in matched],
            'differing_top_level_fields': differing}


async def probe_request_mapping(output):
    import importlib
    import importlib.metadata
    import litellm
    from google.adk.models.lite_llm import LiteLlm
    from google.adk.models.llm_request import LlmRequest
    from google.genai import types
    import inspect
    import hashlib
    from adk_submission import VllmServer
    registry_source = inspect.getsource(VllmServer.create_model_registry)
    print('MODEL_REGISTRY_SOURCE', json.dumps({'sha256': hashlib.sha256(registry_source.encode()).hexdigest(),
                                              'source': registry_source}), flush=True)
    generation_module = importlib.import_module(
        VllmServer.create_model_registry.__globals__['__package__'] + '.resolvers.generation')
    generation_module.install_litellm_reasoning_patch()
    patch_source = inspect.getsource(generation_module)
    print('REASONING_PATCH_SOURCE', json.dumps({'sha256': hashlib.sha256(patch_source.encode()).hexdigest(),
                                               'source': patch_source}), flush=True)
    captured = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            settings = {k: v for k, v in body.items() if k not in ('messages', 'tools', 'tool_choice')}
            captured.append(settings)
            reply = {'id': 'local-mock', 'object': 'chat.completion', 'created': int(time.time()),
                     'model': body.get('model'),
                     'choices': [{'index': 0, 'message': {'role': 'assistant', 'content': 'OK'}, 'finish_reason': 'stop'}],
                     'usage': {'prompt_tokens': 8, 'completion_tokens': 1, 'total_tokens': 9}}
            raw = json.dumps(reply).encode()
            self.send_response(200); self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(raw))); self.end_headers(); self.wfile.write(raw)

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
    litellm.drop_params = True
    rows = []
    try:
        model = LiteLlm(model='hosted_vllm/gemma-4-31b-it-qat-w4a16-ct',
                        api_base='http://127.0.0.1:' + str(server.server_port) + '/v1', api_key='EMPTY')
        for budget in (2048, 512, 0):
            before = len(captured)
            try:
                request = LlmRequest(model=model.model,
                    contents=[types.Content(role='user', parts=[types.Part(text='Return OK')])],
                    config=types.GenerateContentConfig(temperature=0.2, seed=17, max_output_tokens=8192,
                        thinking_config=types.ThinkingConfig(thinking_budget=budget, include_thoughts=True)))
                configured_model = generation_module.apply_thinking_config_to_model(model, request.config)
                async for _ in configured_model.generate_content_async(request, stream=False):
                    pass
                row = {'declared_thinking_budget': budget, 'status': 'completed',
                       'wire_requests': captured[before:]}
            except Exception as exc:
                row = {'declared_thinking_budget': budget, 'status': 'error',
                       'error_type': type(exc).__name__, 'message': str(exc)[:500],
                       'wire_requests': captured[before:]}
            rows.append(row)
            print('THINKING_REQUEST_MAPPING', json.dumps(row), flush=True)
    finally:
        server.shutdown(); server.server_close(); thread.join(timeout=5)
    versions = {}
    for name in ('google-adk', 'litellm', 'google-genai', 'swegemma'):
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
    report = {'rows': rows, 'packages': versions, 'contrast': summarize_wire_contrast(rows),
              'scope': 'Synthetic local HTTP transport check only. No model, task data, protected tests or leaderboard submission.'}
    Path(output).write_text(json.dumps(report, indent=2) + '\n')
    print('THINKING_REQUEST_CONTRAST', json.dumps(report['contrast']), flush=True)
    print('THINKING_REQUEST_MAPPING_COMPLETE', json.dumps(versions), flush=True)
    return report
