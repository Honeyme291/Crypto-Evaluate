import asyncio
import json
import os
import subprocess
import threading
from queue import Queue, Empty
from typing import Any
from config import settings


class MCPClient:
    """Manages stdio connection to the JPBC MCP Server Java process."""

    def __init__(self):
        self._process: subprocess.Popen | None = None
        self._request_id = 0
        self._stdout_queue: Queue = Queue()
        self._stderr_queue: Queue = Queue()
        self._stdout_thread: threading.Thread | None = None
        self._stderr_thread: threading.Thread | None = None

    def _enqueue_output(self, pipe, queue):
        """Thread target: read lines from pipe and put into queue."""
        try:
            for line in iter(pipe.readline, b''):
                queue.put(line)
        except Exception:
            pass
        finally:
            queue.put(None)  # Sentinel: pipe closed

    async def start(self):
        jar_path = settings.JPBC_MCP_SERVER_PATH
        java_path = settings.JAVA_PATH
        self._process = subprocess.Popen(
            [java_path, "-jar", jar_path],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            bufsize=0,
        )
        # Start threads to read stdout/stderr
        self._stdout_thread = threading.Thread(
            target=self._enqueue_output,
            args=(self._process.stdout, self._stdout_queue),
            daemon=True,
        )
        self._stdout_thread.start()
        self._stderr_thread = threading.Thread(
            target=self._enqueue_output,
            args=(self._process.stderr, self._stderr_queue),
            daemon=True,
        )
        self._stderr_thread.start()

        # Send initialize request (_send_request already reads the response)
        await self._send_request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "pbc-crypto-agent", "version": "1.0.0"},
        })
        # Send initialized notification (no response expected)
        await self._send_notification("notifications/initialized", {})

    async def stop(self):
        if self._process:
            self._process.terminate()
            try:
                self._process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._process.kill()

    async def call_tool(self, tool_name: str, arguments: dict[str, Any]) -> Any:
        result = await self._send_request("tools/call", {
            "name": tool_name,
            "arguments": arguments,
        })
        # Extract text content
        if isinstance(result, dict) and "content" in result:
            contents = result["content"]
            if contents and len(contents) > 0:
                text = contents[0].get("text", "")
                # Try to parse as JSON
                try:
                    return json.loads(text)
                except (json.JSONDecodeError, TypeError):
                    return text
        return result

    async def list_tools(self) -> list:
        result = await self._send_request("tools/list", {})
        return result.get("tools", []) if isinstance(result, dict) else []

    async def _send_request(self, method: str, params: dict) -> Any:
        self._request_id += 1
        msg = {
            "jsonrpc": "2.0",
            "id": self._request_id,
            "method": method,
            "params": params,
        }
        data = json.dumps(msg) + "\n"
        self._process.stdin.write(data.encode())
        self._process.stdin.flush()
        return await self._read_response()

    async def _send_notification(self, method: str, params: dict):
        msg = {
            "jsonrpc": "2.0",
            "method": method,
            "params": params,
        }
        data = json.dumps(msg) + "\n"
        self._process.stdin.write(data.encode())
        self._process.stdin.flush()

    async def _read_response(self) -> Any:
        loop = asyncio.get_event_loop()
        line = await loop.run_in_executor(None, self._blocking_read_line)
        if not line:
            raise RuntimeError("MCP server closed connection")
        resp = json.loads(line.decode().strip())
        if "error" in resp:
            raise RuntimeError(f"MCP error: {resp['error']}")
        return resp.get("result")

    def _blocking_read_line(self) -> bytes | None:
        """Blocking read from stdout queue (called in thread pool)."""
        line = self._stdout_queue.get()
        if line is None:
            return None
        return line
