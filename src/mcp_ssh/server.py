import asyncio
import sys
from mcp.server.fastmcp import FastMCP

from .config import load_host_config, HostConfig
from .session import SSHSession

mcp = FastMCP("mcp-ssh")

_config: HostConfig | None = None
_session: SSHSession | None = None


def _get_session() -> SSHSession:
    if _session is None:
        raise RuntimeError("Session not initialised — call main() first")
    return _session


@mcp.tool()
async def exec(command: str, timeout: int = 30) -> dict:
    """Execute a shell command on the remote host and return stdout (stderr merged) and exit code."""
    return await _get_session().exec(command, timeout=timeout)


@mcp.tool()
async def upload(local_path: str, remote_path: str) -> dict:
    """Upload a local file to the remote host via SFTP."""
    return await _get_session().upload(local_path, remote_path)


@mcp.tool()
async def download(remote_path: str, local_path: str) -> dict:
    """Download a file from the remote host to a local path via SFTP."""
    return await _get_session().download(remote_path, local_path)


@mcp.tool()
async def connection_status() -> dict:
    """Return the current SSH connection state and configured host details."""
    session = _get_session()
    assert _config is not None
    return {
        "connected": session.is_connected,
        "host": _config.hostname,
        "user": _config.user,
        "port": _config.port,
        "alias": _config.alias,
    }


async def _shutdown() -> None:
    if _session is not None:
        await _session.close()


def main() -> None:
    global _config, _session
    try:
        _config = load_host_config()
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    _session = SSHSession(_config)
    try:
        mcp.run(transport="stdio")
    finally:
        asyncio.run(_shutdown())


if __name__ == "__main__":
    main()
