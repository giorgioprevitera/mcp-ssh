# mcp-ssh

An MCP server that lets Claude Code execute commands and transfer files on a remote SSH host during a session.

## Requirements

- Python 3.11+
- [Poetry](https://python-poetry.org/)
- A host entry in `~/.ssh/config`

## Installation

```bash
git clone <repo>
cd mcp-ssh
poetry install
```

## Configuration

Set `MCP_SSH_HOST` to any alias defined in your `~/.ssh/config`. The server reads all connection details (hostname, user, port, identity file) from there — no duplication needed.

Example `~/.ssh/config` entry:

```
Host my-dev-server
    HostName 192.168.1.100
    User ubuntu
    IdentityFile ~/.ssh/id_ed25519
    Port 22
```

## Claude Code integration

Add to `~/.claude/settings.json` (global) or `.mcp.json` (project-local):

```json
{
  "mcpServers": {
    "ssh": {
      "command": "poetry",
      "args": ["--directory", "/path/to/mcp-ssh", "run", "mcp-ssh"],
      "env": {
        "MCP_SSH_HOST": "my-dev-server"
      }
    }
  }
}
```

## Tools

| Tool | Description |
|------|-------------|
| `exec(command, timeout?)` | Run a shell command; returns `{stdout, stderr, exit_code}` |
| `upload(local_path, remote_path)` | Upload a file via SFTP |
| `download(remote_path, local_path)` | Download a file via SFTP |
| `connection_status()` | Show connection state and host info |

The connection is established lazily on the first tool call and reused for the session lifetime.

## Development

```bash
# Run the server directly (requires MCP_SSH_HOST to be set)
MCP_SSH_HOST=my-dev-server poetry run mcp-ssh

# Inspect tools via the MCP inspector
npx @modelcontextprotocol/inspector poetry run mcp-ssh
```
