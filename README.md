# RepoPilot

An assistant for understanding and debugging GitHub repositories with the AI model you choose.
It runs on your own computer.

## What it does
- Indexes a public repository; search by name or keyword, with classes and functions (Java, Python, JS, TS)
- Answers questions about the code with file and line references
- Debugs: proposes a fix, runs the tests in Docker, retries up to 3 times, has the AI review it
- Opens a pull request after you confirm, on repositories you can push to
- Health page: TODOs, long functions, files without a matching test, unpinned Python packages
- Saved notes per repository, a read-only MCP server and a small benchmark

## Requirements
Python 3.10+, Node.js 22+, Git. Docker is needed for tests and debugging.

## Run
In the project folder:

    python -m venv .venv
    .venv\Scripts\Activate.ps1          # macOS/Linux: source .venv/bin/activate
    pip install -r requirements.txt
    uvicorn app.main:app --reload

In a second terminal:

    cd web
    npm install
    npm run dev

Open the address it prints. On **Ask AI**, connect OpenRouter, paste an OpenAI or Anthropic API key,
or use a local Ollama model.

## GitHub sign-in (optional)
Click **Sign in with GitHub** and enter the code. It requests `public_repo`, which can write to all
your public repositories. The token is kept in memory until the server stops.
Forks can use their own OAuth app (Device Flow enabled) by setting `GITHUB_CLIENT_ID`.

## MCP server
Add repositories in the app first, then add this to your MCP client, using your own paths. Tools are
read-only except `run_test_suite`, which stays off unless you add `"env": {"REPOPILOT_MCP_ALLOW_TESTS": "1"}`.


    {"mcpServers": {"repopilot": {
      "command": "C:\\path\\to\\repopilot\\.venv\\Scripts\\python.exe",
      "args": ["C:\\path\\to\\repopilot\\run_mcp.py"]}}}

## Tests and benchmark
    python -m pytest
    python bench.py --model <model id>    # needs AI_API_KEY and Docker; add --resume to continue

The benchmark plants 30 bugs in a small Python shop project in `benchmarks/`. It is much simpler
than real software, so don't read its score as a general success rate.

## Safety and limits
- Local use only: there are no user accounts, so don't put it on a public server.
- Code excerpts and notes are sent to the AI provider you choose.
- Tests run in Docker with resource limits and no network. Downloading dependencies beforehand does
  use the network and can run code from the repository. Only run repositories you reasonably trust.
- Tests and debugging support Maven and Python (`requirements.txt`) projects.
- Passing tests don't prove a fix is correct. Read the diff.
- Search is keyword based, and data is stored as JSON files.

## License
MIT. See [LICENSE](LICENSE).
