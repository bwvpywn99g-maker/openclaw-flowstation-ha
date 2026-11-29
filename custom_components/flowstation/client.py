"""Async client for FlowStation's HTTP and WebSocket control API."""
from __future__ import annotations

import json
from urllib.parse import urlparse, urlunparse

from aiohttp import ClientSession, ClientTimeout


class FlowStationError(Exception):
    """FlowStation request failed."""


class FlowStationClient:
    def __init__(self, host: str, port: int, username: str = "", password: str = "") -> None:
        host = host.strip().rstrip("/")
        if not host.startswith(("http://", "https://")):
            host = f"http://{host}"
        parsed = urlparse(host)
        self._scheme = parsed.scheme
        self._host = parsed.hostname or ""
        self._port = parsed.port or port
        self._base = f"{self._scheme}://{self._host}:{self._port}"
        self._username = username
        self._password = password
        self._session: ClientSession | None = None

    async def connect(self) -> None:
        self._session = ClientSession(timeout=ClientTimeout(total=10))
        # FlowStation commonly runs on a trusted local LAN without dashboard auth.
        # If credentials are configured, authenticate; otherwise use open local access.
        if self._username or self._password:
            if not self._username or not self._password:
                await self.close()
                raise FlowStationError("Both username and password are required")
            async with self._session.post(
                f"{self._base}/api/login",
                json={"username": self._username, "password": self._password},
            ) as response:
                if response.status != 200:
                    await self.close()
                    raise FlowStationError("FlowStation login failed")

    async def close(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()
        self._session = None

    async def check(self) -> dict:
        if not self._session:
            raise FlowStationError("Client is not connected")
        async with self._session.get(f"{self._base}/api/system") as response:
            if response.status != 200:
                raise FlowStationError(f"FlowStation status check failed ({response.status})")
            return await response.json()

    async def send_dapnet(self, *, text: str, callsigns: list[str], groups: list[str], emergency: bool = False) -> dict:
        return await self._post("/api/dapnet/send", {
            "text": text, "callSignNames": callsigns,
            "transmitterGroupNames": groups, "emergency": emergency,
        })

    async def _post(self, path: str, body: dict) -> dict:
        if not self._session:
            raise FlowStationError("Client is not connected")
        async with self._session.post(f"{self._base}{path}", json=body) as response:
            data = await response.json(content_type=None)
            if response.status != 200 or not data.get("ok", False):
                raise FlowStationError(data.get("error", f"HTTP {response.status}"))
            return data

    async def send_ws(self, payload: dict) -> None:
        """Send one operator command; never retries because duplicate radio sends are unsafe."""
        if not self._session:
            raise FlowStationError("Client is not connected")
        scheme = "wss" if self._scheme == "https" else "ws"
        url = f"{scheme}://{self._host}:{self._port}/ws"
        async with self._session.ws_connect(url, heartbeat=20) as ws:
            await ws.send_str(json.dumps(payload))
            # The current command protocol has no per-command acknowledgement.
            # Do not retry: a timeout could otherwise cause duplicate RF transmissions.
