import subprocess
from typing import IO, Any
from queue import Queue
from threading import Thread
import json
import time
from queue import Empty
import sys
from openai import OpenAI

class JsonRpcStdioClient:
    def __init__(self, command: list[str]):
        self.proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1)
        self._id = 0
        self._stdout_q: Queue[str] = Queue[str]()
        self._stderr_q: Queue[str] = Queue[str]()
        self._stdout_thread = Thread(target=self._stdout_reader)
        self._stderr_thread = Thread(target=self._stderr_reader)
        self._stdout_thread.start()
        self._stderr_thread.start()

    @staticmethod
    def _reader(pipe: IO[str], q: Queue[str]) -> None:
        for line in pipe:
            q.put(line)

    def request(self, method: str, params: dict[str, Any] | None = None, timeout: float = 30.0) -> str:
        if self.proc.poll() is not None:
            raise RuntimeError("Agent process has exited")
        self._id += 1
        req = {
            "jsonrpc": "2.0",
            "id": self._id,
            "method": method,
            "params": params or {},
        }
        payload = json.dumps(req) + "\n"
        self.proc.stdin.write(payload)
        self.proc.stdin.flush()

        while True:
            try:
                line = self._stdout_q.get(timeout=timeout)
            except Empty:
                self._drain_stderr()
                raise TimeoutError(f"Request {self._id} timed out")

            line = line.strip()
            if  not line:
                continue

            msg = json.loads(line)
            if "id" not in msg:
                continue
            if msg["id"] != self._id:
                continue
            if "error" in msg:
                raise RuntimeError(msg["error"]["message"])
            return msg["result"]
    
    def _drain_stderr(self) -> None:
        while True:
            try:
                err = self._stderr_q.get_nowait()
                sys.stderr.write(err)
            except Empty:
                break
    
    def _close(self) -> None:
        if self.proc.poll() is None:
            self.proc.terminate()


def mcp_tools_to_openai(tools_list: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for tool in tools_list.get("tools", []):
        out.append({
            "type": "function",
            "name": tool["name"],
            "description": tool.get("description", ""),
            "parameters": tool.get("parameters", {"type": "object", "properties": {}}),
        })
    return out

def normalize_mcp_tools(result: Any) -> str:
    if isinstance(result, str):
        return result
    return json.dumps(result, ensure_ascii=False)

def extract_text_from_response(response: Any) -> str:
    parts = []
    output = getattr(response, "output", []) or []

    for item in output:
        if getattr(item, "type", None) == "message":
            content = getattr(item, "content", []) or []
            for c in content:
                if getattr(c, "type", None) == "output_text":
                    parts.append(getattr(c, "text", ""))
    return "\n".join(p for p in parts if p).strip()



def main() -> None:
    clent = OpenAI()

    mcp = JsonRpcStdioClient([sys.executable, "app/mcp_server/run.py"])

    try:
        mcp.request("initialize", 
        {
            "protocolVersion": "2025-11-05",
            "capabilities": {},
            "clientInfo": {
                "name": "Agent",
                "version": "0.1.0",
            }
        })

    user_promt = 
    
