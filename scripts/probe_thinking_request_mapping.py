"""Check ADK/LiteLLM's actual HTTP settings against a local mock provider.

No model is loaded. The only prompt is an own synthetic 'Return OK' message.
Never interpret this transport check as a coding-agent benchmark result.
"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading
import time


async def probe_request_mapping(output):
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
        model = LiteLlm(model='openai/gemma-4-31b-it-qat-w4a16-ct',
                        api_base='http://127.0.0.1:' + str(server.server_port) + '/v1', api_key='EMPTY')
        for budget in (2048, 512, 0):
            before = len(captured)
            try:
                request = LlmRequest(model='gemma-4-31b-it-qat-w4a16-ct',
                    contents=[types.Content(role='user', parts=[types.Part(text='Return OK')])],
                    config=types.GenerateContentConfig(temperature=0.2, seed=17, max_output_tokens=8192,
                        thinking_config=types.ThinkingConfig(thinking_budget=budget, include_thoughts=True)))
                async for _ in model.generate_content_async(request, stream=False):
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
    report = {'rows': rows, 'packages': versions,
              'scope': 'Synthetic local HTTP transport check only. No model, task data, protected tests or leaderboard submission.'}
    Path(output).write_text(json.dumps(report, indent=2) + '\n')
    print('THINKING_REQUEST_MAPPING_COMPLETE', json.dumps(versions), flush=True)
    return report
