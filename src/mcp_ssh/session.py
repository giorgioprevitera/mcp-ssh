import asyncio
import asyncssh

from .config import HostConfig


class SSHSession:
    def __init__(self, config: HostConfig) -> None:
        self._config = config
        self._conn: asyncssh.SSHClientConnection | None = None

    @property
    def is_connected(self) -> bool:
        return self._conn is not None and not self._conn.is_closed()

    async def ensure_connected(self) -> None:
        if self.is_connected:
            return

        connect_kwargs: dict = {
            "host": self._config.hostname,
            "port": self._config.port,
            "username": self._config.user,
            "known_hosts": None,  # trust host on first connect; change to a known_hosts file for stricter security
        }

        self._conn = await asyncssh.connect(**connect_kwargs)

    async def exec(self, command: str, timeout: int = 30) -> dict:
        await self.ensure_connected()
        try:
            result = await asyncio.wait_for(
                self._conn.run(command, check=False),  # type: ignore[union-attr]
                timeout=timeout,
            )
        except asyncssh.DisconnectError:
            self._conn = None
            raise RuntimeError("SSH connection lost while running command")
        except asyncio.TimeoutError:
            raise RuntimeError(f"Command timed out after {timeout}s: {command}")

        return {
            "stdout": result.stdout or "",
            "stderr": result.stderr or "",
            "exit_code": result.exit_status if result.exit_status is not None else -1,
        }

    async def upload(self, local_path: str, remote_path: str) -> dict:
        await self.ensure_connected()
        try:
            async with self._conn.start_sftp_client() as sftp:  # type: ignore[union-attr]
                await sftp.put(local_path, remote_path)
        except asyncssh.DisconnectError:
            self._conn = None
            raise RuntimeError("SSH connection lost during upload")
        return {"success": True, "message": f"Uploaded {local_path} → {remote_path}"}

    async def download(self, remote_path: str, local_path: str) -> dict:
        await self.ensure_connected()
        try:
            async with self._conn.start_sftp_client() as sftp:  # type: ignore[union-attr]
                await sftp.get(remote_path, local_path)
        except asyncssh.DisconnectError:
            self._conn = None
            raise RuntimeError("SSH connection lost during download")
        return {"success": True, "message": f"Downloaded {remote_path} → {local_path}"}

    async def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            await self._conn.wait_closed()
            self._conn = None
