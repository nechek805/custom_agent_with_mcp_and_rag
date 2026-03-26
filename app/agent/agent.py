import subprocess
from typing import IO, Any
from queue import Queue
from threading import Thread
import json
import time
from queue import Empty
import sys
from openai import OpenAI
import os
import threading
from dotenv import load_dotenv

class JsonRpcStdioClient:
    def __init__(self, command: list[str]):
        self.proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1)
        self._id = 0
        self._stdout_q: Queue[str] = Queue[str]()
        self._stderr_q: Queue[str] = Queue[str]()
        self.stdout_thread = threading.Thread(
            target=self._reader,
            args=(self.proc.stdout, self._stdout_q),
            daemon=True,
        )
        self.stderr_thread = threading.Thread(
            target=self._reader,
            args=(self.proc.stderr, self._stderr_q),
            daemon=True,
        )
        self.stdout_thread.start()
        self.stderr_thread.start()

    @staticmethod
    def _reader(pipe: IO[str], q: Queue[str]) -> None:
        for line in pipe:
            q.put(line)

    def request(self, method: str, params: dict[str, Any] | None = None, timeout: float = 5.0) -> str:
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
        # FastMCP exposes JSON schema in inputSchema, not parameters.
        schema = (
            tool.get("inputSchema")
            or tool.get("parameters")
            or {"type": "object", "properties": {}}
        )
        out.append({
            "type": "function",
            "name": tool["name"],
            "description": tool.get("description", ""),
            "parameters": schema,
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
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY") )

    mcp = JsonRpcStdioClient([sys.executable, "-m", "app.mcp_server.run"])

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

        tools_list  = mcp.request("tools/list")
        openai_tools = mcp_tools_to_openai(tools_list)

        user_promt = input("Enter your prompt: ")

        if not user_promt:
            print("No prompt provided")
            return

        system_promt = (
            "You are a coding assistant. You are given a prompt and you need to help the user with their coding needs."
            "You can inspect the local project and write files using tools. "
            "When implementing code, prefer making concrete file edits. "
            "Explain briefly what you changed at the end."
        )

        response = client.responses.create(
            model="gpt-5.2-pro",
            input=[
                {"role": "system", "content": system_promt},
                {"role": "user", "content": user_promt},
            ],
            tools = openai_tools,
        )
        print("Response: ", response)

        while True:
            function_calls = []
            for item in getattr(response, "output", []) or []:
                if getattr(item, "type", None) == "function_call":
                    function_calls.append(item)
            if not function_calls:
                break
            
            print("Function calls: ", function_calls)

            followup_items = []

            for call in function_calls:
                tool_name = call.name

                args = json.loads(call.arguments or "{}")

                print(f"Calling tool: {tool_name} with args: {args}")
                result = mcp.request(
                    "tools/call",
                    {
                        "name": tool_name,
                        "arguments": args,
                    }
                )

                followup_items.append(
                    {
                        "type": "function_call_output",
                        "call_id": call.call_id,
                        "output": normalize_mcp_tools(result),
                    }
                )

            response = client.responses.create(
                model="gpt-4o-mini",
                previous_response_id=response.id,
                input=followup_items,
                tools=openai_tools,
            )

            final_text = extract_text_from_response(response)
            print("Assistant: ", final_text)
    finally:
        mcp._close()
