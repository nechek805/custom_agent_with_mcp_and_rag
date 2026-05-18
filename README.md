# Custom Agent with MCP and RAG

An AI-powered coding assistant that uses the OpenAI API and Model Context Protocol (MCP) to autonomously read, write, and manage files — enabling it to scaffold and generate code from natural language prompts.

## Architecture

```
main.py
  └── agent.py          # OpenAI tool-calling loop
        └── subprocess → mcp_server/run.py   # FastMCP server (stdio JSON-RPC)
                              └── services/directory.py  # File system tools
```

1. `main.py` boots the agent with a prompt.
2. `agent.py` starts the MCP server as a subprocess and communicates over stdio JSON-RPC.
3. The agent calls the OpenAI API; OpenAI returns tool calls.
4. Tool calls are forwarded to the MCP server, which executes file system operations.
5. Results feed back into the next OpenAI call until the task is complete.

## Tech Stack

| Layer | Library |
|-------|---------|
| AI engine | OpenAI SDK (GPT-4o-mini / GPT-5) |
| MCP framework | FastMCP 1.2.26 |
| Web server | Uvicorn + Starlette |
| Validation | Pydantic |
| Config | python-dotenv |

## Prerequisites

- Python 3.10+
- An OpenAI API key

## Installation

```bash
git clone <repo-url>
cd custom_agent_with_mcp_and_rag
pip install -r requirements.txt
```

Create a `.env` file in the project root:

```env
OPENAI_API_KEY=sk-...
```

## Usage

```bash
python main.py
```

The agent will execute the hardcoded prompt (`"make simple flask app"` by default) and write generated files into `project_files/`.

## Project Structure

```
custom_agent_with_mcp_and_rag/
├── main.py                        # Entry point
├── requirements.txt               # Python dependencies
├── .env                           # API key (not committed)
├── app/
│   ├── agent/
│   │   └── agent.py              # OpenAI + MCP tool-calling loop
│   └── mcp_server/
│       ├── config.py             # FastMCP app setup
│       ├── run.py                # MCP server entry point
│       └── services/
│           └── directory.py     # File system tool implementations
└── project_files/                # Output workspace for generated code
```

## Available MCP Tools

| Tool | Description |
|------|-------------|
| `list_files` | List files in a directory |
| `read_file` | Read file contents |
| `write_file` | Overwrite a file |
| `create_file` | Create a new file |
| `create_folder` | Create a directory |
| `delete_file` | Delete a file |
| `fetch_website` | Fetch a URL and return its content |

## License

MIT — see [LICENSE](LICENSE).
