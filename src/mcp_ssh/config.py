import os
from pathlib import Path
from dataclasses import dataclass

from sshconf import read_ssh_config


@dataclass
class HostConfig:
    alias: str
    hostname: str
    user: str
    port: int
    identity_file: str | None
    no_sftp: bool


def load_host_config() -> HostConfig:
    alias = os.environ.get("MCP_SSH_HOST")
    if not alias:
        raise RuntimeError("MCP_SSH_HOST environment variable is not set")

    ssh_config_path = Path.home() / ".ssh" / "config"
    if not ssh_config_path.exists():
        raise RuntimeError(f"SSH config file not found: {ssh_config_path}")

    cfg = read_ssh_config(str(ssh_config_path))

    try:
        host = cfg.host(alias)
    except KeyError:
        raise RuntimeError(f"Host '{alias}' not found in {ssh_config_path}")

    hostname = host.get("hostname", alias)
    user = host.get("user", os.environ.get("USER", "root"))
    port = int(host.get("port", 22))

    identity_file = host.get("identityfile")
    if identity_file:
        identity_file = str(Path(identity_file).expanduser())

    return HostConfig(
        alias=alias,
        hostname=hostname,
        user=user,
        port=port,
        identity_file=identity_file,
        no_sftp=bool(os.environ.get("MCP_SSH_NO_SFTP", "")),
    )
