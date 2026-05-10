import asyncio
import uuid
import asyncssh

from .config import HostConfig

_SENTINEL = "__MCP_SSH_DONE__"


class SSHSession:
    def __init__(self, config: HostConfig) -> None:
        self._config = config
        self._conn: asyncssh.SSHClientConnection | None = None
        self._process: asyncssh.SSHClientProcess | None = None
        self._lock: asyncio.Lock = asyncio.Lock()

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
            "known_hosts": None,
        }
        self._conn = await asyncssh.connect(**connect_kwargs)
        self._process = None

    async def ensure_shell(self) -> None:
        await self.ensure_connected()
        if self._process is None:
            self._process = await self._conn.create_process(  # type: ignore[union-attr]
                "bash",
                stdin=asyncssh.PIPE,
                stdout=asyncssh.PIPE,
                stderr=asyncssh.STDOUT,
            )

    async def exec(self, command: str, timeout: int = 30) -> dict:
        async with self._lock:
            await self.ensure_shell()
            marker = uuid.uuid4().hex
            sentinel = f"{_SENTINEL}:{marker}:"
            self._process.stdin.write(f"{{ {command}; }}; echo '{sentinel}'$?\n")  # type: ignore[union-attr]

            lines: list[str] = []
            exit_code = -1

            async def read_until_done() -> None:
                nonlocal exit_code
                async for line in self._process.stdout:  # type: ignore[union-attr]
                    if line.startswith(sentinel):
                        try:
                            exit_code = int(line[len(sentinel):].strip())
                        except ValueError:
                            pass
                        return
                    lines.append(line)

            try:
                await asyncio.wait_for(read_until_done(), timeout=timeout)
            except asyncio.TimeoutError:
                self._process = None  # shell in unknown state, force restart on next call
                raise RuntimeError(f"Command timed out after {timeout}s: {command}")
            except asyncssh.DisconnectError:
                self._conn = None
                self._process = None
                raise RuntimeError("SSH connection lost while running command")

            return {
                "stdout": "".join(lines),
                "stderr": "",
                "exit_code": exit_code,
            }

    async def upload(self, local_path: str, remote_path: str) -> dict:
        await self.ensure_connected()
        try:
            async with self._conn.start_sftp_client() as sftp:  # type: ignore[union-attr]
                await sftp.put(local_path, remote_path)
        except asyncssh.DisconnectError:
            self._conn = None
            self._process = None
            raise RuntimeError("SSH connection lost during upload")
        return {"success": True, "message": f"Uploaded {local_path} → {remote_path}"}

    async def download(self, remote_path: str, local_path: str) -> dict:
        await self.ensure_connected()
        try:
            async with self._conn.start_sftp_client() as sftp:  # type: ignore[union-attr]
                await sftp.get(remote_path, local_path)
        except asyncssh.DisconnectError:
            self._conn = None
            self._process = None
            raise RuntimeError("SSH connection lost during download")
        return {"success": True, "message": f"Downloaded {remote_path} → {local_path}"}

    async def close(self) -> None:
        if self._process is not None:
            self._process.close()
            self._process = None
        if self._conn is not None:
            self._conn.close()
            await self._conn.wait_closed()
            self._conn = None
