# Client MCP minimal (HTTP « streamable ») pour piloter PS5Upload : envoi + installation.
# Le serveur MCP de PS5Upload écoute sur http://127.0.0.1:19113/mcp quand l'app tourne.
from __future__ import annotations
import json
import urllib.request


class McpError(RuntimeError):
    pass


class Ps5UploadMcp:
    def __init__(self, url: str = "http://127.0.0.1:19113/mcp"):
        self.url = url
        self.session = None
        self._next_id = 0

    def _post(self, payload: dict, session: str | None = None) -> dict:
        headers = {"Content-Type": "application/json",
                   "Accept": "application/json, text/event-stream"}
        if session:
            headers["Mcp-Session-Id"] = session
        request = urllib.request.Request(self.url, data=json.dumps(payload).encode(), headers=headers)
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read().decode()
            session = response.headers.get("Mcp-Session-Id", session)
            content_type = response.headers.get("Content-Type", "")
        if body and "text/event-stream" in content_type:
            for line in body.splitlines():
                if line.startswith("data:"):
                    body = line[5:].strip()
                    break
        return {"session": session, "body": json.loads(body) if body else {}}

    def _rpc(self, method: str, params: dict, notify: bool = False) -> dict | None:
        self._next_id += 1
        payload = {"jsonrpc": "2.0", "method": method, "params": params}
        if not notify:
            payload["id"] = self._next_id
        result = self._post(payload, self.session)
        self.session = result["session"] or self.session
        return None if notify else result["body"]

    def connect(self) -> dict:
        init = self._rpc("initialize", {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "driver-ps5-auto-builder", "version": "1.0"},
        })
        if "error" in init:
            raise McpError(f"initialisation MCP refusée : {init['error']}")
        self._rpc("notifications/initialized", {}, notify=True)
        return init["result"]

    def tools(self) -> list[dict]:
        listing = self._rpc("tools/list", {})
        return listing.get("result", {}).get("tools", [])

    def call(self, tool: str, arguments: dict, timeout: int = 3600) -> str:
        result = self._rpc("tools/call", {"name": tool, "arguments": arguments})
        if "error" in result:
            raise McpError(f"{tool} a échoué : {result['error']}")
        content = result.get("result", {}).get("content", [])
        return "\n".join(item.get("text", "") for item in content if item.get("type") == "text")

    def send_and_install(self, package: str, console: str | None = None) -> str:
        """Envoie le FPKG à la PS5 puis installe. Les noms d'outils exacts sont découverts via tools()."""
        tools = self.tools()
        def pick(*keywords):
            for tool in tools:
                name = tool["name"].lower()
                if all(word in name for word in keywords):
                    return tool["name"]
            raise McpError(f"Outil introuvable parmi : {[t['name'] for t in tools]}")
        send = pick("send")
        output = self.call(send, {"package": package, **({"console": console} if console else {})})
        install = pick("install")
        output += "\n" + self.call(install, {"package": package})
        return output
