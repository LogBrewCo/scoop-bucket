# LogBrew Scoop Bucket

Official [Scoop](https://scoop.sh) bucket for the [LogBrew CLI](https://github.com/LogBrewCo/cli) on Windows.

[LogBrew](https://logbrew.co) collects errors, logs, traces, metrics, and product analytics for developers and any AI coding agent, with a generous free tier and no card needed.

## Install

```powershell
scoop bucket add logbrew https://github.com/LogBrewCo/scoop-bucket
scoop install logbrew
```

## Quickstart

Sign in, check your connection, and add the hosted [LogBrew MCP server](https://docs.logbrew.co/guides/mcp) (`https://logbrew.co/mcp`) to your AI coding agents:

```powershell
logbrew login
logbrew doctor
logbrew mcp install
```

## Update

```powershell
scoop update logbrew
```

## Verify

```powershell
logbrew --version
```

Read the [LogBrew CLI guide](https://docs.logbrew.co/guides/cli) for commands and setup, and the [LogBrew MCP guide](https://docs.logbrew.co/guides/mcp) to connect Claude Code, Codex, Cursor, VS Code, Gemini CLI, or OpenCode to `https://logbrew.co/mcp`.
