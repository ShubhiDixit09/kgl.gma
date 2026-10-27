# Kaggle Workspace connection

Private connection package for Kaggle's existing official MCP server.

- Endpoint: https://www.kaggle.com/mcp
- Transport: streamable HTTP.
- Authentication: managed API-key connection, Authorization Bearer, as documented by Kaggle.
- Private personal plugin: plugins_6ae10e0219f481918435fb13497683ce
- Release: pluginrel_6ae10e04aae4819184c727f87c1b1158
- Plugin page: https://chatgpt.com/plugins/plugins_6ae10e0219f481918435fb13497683ce

The server answered MCP initialize and tools/list from the executor on28October2026.
76 tools were listed, including get_notebook_info, save_notebook,
get_notebook_session_status and get_accelerator_quota. An unauthenticated private
notebook read returned Permission 'kernels.get' was denied. Authenticated read,
source upload, attachment retention and execution remain unverified.

Open the private plugin page and complete its connection form. If a token is
requested, obtain one through https://www.kaggle.com/settings/api and enter it
only into that secret form. Never put tokens into chat, these files or GitHub.
Package metadata contains no credentials. Creating the plugin does not mean the
account is connected or that the notebook has been fixed.

After connection, first read the existing notebook and its data sources. Save
only the exact locally verified source, then read it back and verify its digest
and all inputs before starting a CPU diagnostic. Inspect actual runtime and
output. The competition submission restriction remains: do not submit yet.

A historical report describes save_notebook dropping data-source fields. Verify
current behavior rather than assuming that report still applies; do not launch
GPU work with missing data. Do not change or stop unrelated notebooks.

References:
https://www.kaggle.com/docs/mcp
https://www.kaggle.com/blog/kaggles-official-mcp-server
https://www.kaggle.com/discussions/product-feedback/727647
