from pathlib import Path
from app.mcp_server.config import mcp, ROOT_DIR



def safe_path(path: str) -> Path:
    return ROOT_DIR / path

@mcp.tool()
def list_files(path: str) -> list[str]:
    return [file.name for file in safe_path(path).glob("*")]

@mcp.tool()
def read_file(path: str) -> str:
    return safe_path(path).read_text()

@mcp.tool()
def write_file(path: str, content: str) -> None:
    safe_path(path).write_text(content)

@mcp.tool()
def delete_file(path: str) -> None:
    safe_path(path).unlink()

@mcp.tool()
def create_file(path: str, content: str) -> None:
    safe_path(path).write_text(content)
