# yfinance-gateway

A self-hosted HTTP and MCP service built on yfinance, so projects and AI tools in any language can access Yahoo Finance data and optionally persist what they retrieve.

## Run

```bash
uv sync
uv run yfinance-gateway
```

Settings are read from `.env` on startup. The API listens on `127.0.0.1:5001`; documentation is at `http://127.0.0.1:5001/docs`.

## MCP

The same service logic is available over MCP in two ways.

**Streamable HTTP**, served with the API at `http://127.0.0.1:5001/mcp`.

**stdio**, launched by the MCP client; the API does not need to be running:

```bash
uv run yfinance-gateway mcp
```

Example MCP client configuration:

```json
{
  "mcpServers": {
    "yfinance-gateway": {
      "command": "uv",
      "args": ["--directory", "/absolute/path/to/yfinance-gateway", "run", "yfinance-gateway", "mcp"],
      "env": { "PERSIST_DATA": "false" }
    }
  }
}
```

Replace `/absolute/path/to/yfinance-gateway` with the project path, and point `command` at the absolute `uv` executable if the client cannot find `uv` on its `PATH`. Remove the `env` override to use the project `.env` settings instead.

## PostgreSQL persistence

Persistence is disabled by default. To enable it, set `PERSIST_DATA=true` and add a `POSTGRES_PASSWORD` to your existing `.env`. See `.env.example` for connection settings.

```bash
docker compose up -d --wait db
uv run yfinance-gateway
```

Tables are created automatically on startup.

`PERSIST_DATA=false` runs without a database. The local PostgreSQL container is bound to localhost and uses a persistent Docker volume. Do not commit `.env` or remove the database volume unless you intend to lose its data. Restart the service after changing settings.

## Disclaimer

This is an independent, self-hosted service. It is not affiliated with or endorsed by Yahoo, yfinance's maintainers, or any data provider. The service and its data are provided as-is, without guarantees of accuracy, availability, or suitability. You are responsible for how you use the service and for complying with the terms that apply to the underlying data.
