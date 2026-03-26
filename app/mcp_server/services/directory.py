from pathlib import Path
from app.mcp_server.config import mcp, ROOT_DIR
import requests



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
    print(f"Writing file: {path}")
    safe_path(path).write_text(content)

@mcp.tool()
def delete_file(path: str) -> None:
    safe_path(path).unlink()

@mcp.tool()
def create_file(path: str, content: str) -> None:
    print(f"Creating file: {path}")
    safe_path(path).write_text(content)

@mcp.tool()
def create_folder(path: str) -> None:
    print(f"Creating folder: {path}")
    safe_path(path).mkdir(parents=True, exist_ok=True)


@mcp.tool()
def fetch_website(url: str) -> str:
    print(f"Fetching website: {url}")
    return requests.get(url).text



def delete_folder(path: str) -> None:
    print(f"Deleting folder: {path}")
    safe_path(path).rmdir()


def delete_file(path: str) -> None:
    print(f"Deleting file: {path}")
    safe_path(path).unlink()

def rename_file(path: str, new_name: str) -> None:
    print(f"Renaming file: {path} to {new_name}")
    safe_path(path).rename(safe_path(new_name))

def rename_folder(path: str, new_name: str) -> None:
    print(f"Renaming folder: {path} to {new_name}")
    safe_path(path).rename(safe_path(new_name))