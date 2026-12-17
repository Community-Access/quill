"""Run Quill from a checkout regardless of the MCP client's working directory."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from quill.mcp_server.__main__ import main  # noqa: E402

if __name__ == "__main__":
    main()
