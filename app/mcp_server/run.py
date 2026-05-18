from app.mcp_server.config import mcp
from app.mcp_server.services.directory import *


if __name__ == "__main__":
    mcp.run(transport="stdio")