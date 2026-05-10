# mcp-ssh

An MCP server that lets Claude Code execute commands and transfer files on a remote SSH host during a session.

Commands run in a persistent shell — `cd`, environment variables, and other state carry over between calls.

## Requirements

- Python 3.11+
- [pipx](https://pipx.pypa.io/) (recommended) or pip
- A host entry in `~/.ssh/config`
- If your SSH key is encrypted, add it to your SSH agent with `ssh-add` before starting Claude Code

## Installation

```bash
git clone https://github.com/giorgioprevitera/mcp-ssh
cd mcp-ssh
pipx install .
```

## Configuration

Add to `~/.mcp.json`:

```json
{
  "mcpServers": {
    "ssh": {
      "command": "/Users/yourname/.local/bin/mcp-ssh",
      "env": {
        "MCP_SSH_HOST": "my-dev-server"
      }
    }
  }
}
```

Use the full path to the binary (find it with `which mcp-ssh`). Claude Code may not inherit `~/.local/bin` from your shell PATH, especially on macOS.

Set `MCP_SSH_HOST` to any alias defined in `~/.ssh/config`. The server reads all connection details (hostname, user, port, identity file) from there — no duplication needed.

Example `~/.ssh/config` entry:

```
Host my-dev-server
    HostName 192.168.1.100
    User ubuntu
    Port 22
```

## Tools

| Tool | Description |
|------|-------------|
| `exec(command, timeout?)` | Run a shell command; returns `{stdout, exit_code}` (stderr is merged into stdout) |
| `upload(local_path, remote_path)` | Upload a file |
| `download(remote_path, local_path)` | Download a file |
| `connection_status()` | Show connection state and host info |

## Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `MCP_SSH_HOST` | — | **Required.** Alias from `~/.ssh/config` |
| `MCP_SSH_NO_SFTP` | unset | Set to `1` to transfer files via base64 over the shell instead of SFTP. Useful when the SFTP subsystem is disabled on the remote host. |

## Development

```bash
poetry install

# Run the server directly
MCP_SSH_HOST=my-dev-server poetry run mcp-ssh

# Inspect tools via the MCP inspector
npx @modelcontextprotocol/inspector poetry run mcp-ssh
```
