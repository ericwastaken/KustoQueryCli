# Kusto Query CLI

Run KQL against Azure Data Explorer from the command line or an MCP client.
You need Python 3.12 or newer, [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli)
on your PATH, and an Azure account with access to your cluster.

## Install

Use `pipx install kusto-query-cli` or `uv tool install kusto-query-cli` for an
isolated installation. With pip, activate a virtual environment first.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install kusto-query-cli
kusto-query-cli --version
az login
```

## Run a query

Replace the cluster, database and table placeholders with your own values.
`kusto-query-cli` and `k2json` write JSON. Use `k2csv` for CSV.

```bash
kusto-query-cli --adxUrl 'https://<cluster>' --database '<database>' --query '<table> | take 10'
k2csv --adxUrl 'https://<cluster>' --database '<database>' --queryFile query.kql > result.csv
```

To run directly with uv, try `uvx kusto-query-cli --help`. For a one-shot
JSON action, use `printf '%s\n' '{"action":"AUTH_STATUS"}' | kusto-wrapper`.

## Connect an MCP client

Use the installed executable's absolute path from `command -v kusto-mcp` and
make sure the client can find `az`. This example leaves login and logout to
the host Azure CLI.

```json
{
    "mcpServers": {
        "kusto-query": {
            "command": "/absolute/path/to/kusto-mcp",
            "env": {"MCP_AZURE_AUTH_MODE": "host_shared"}
        }
    }
}
```

Start with `AUTH_STATUS` and `MANIFEST`. See the
[MCP guide](https://github.com/ericwastaken/KustoQueryCli/blob/main/docs/use/mcp.md),
[CLI reference](https://github.com/ericwastaken/KustoQueryCli/blob/main/docs/reference/cli.md)
and [authentication guide](https://github.com/ericwastaken/KustoQueryCli/blob/main/docs/use/authentication.md).
