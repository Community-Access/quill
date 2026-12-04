"""Start loopback API with an externally configured verifier and restricted DSN."""

import os
from pathlib import Path

from backend import create_app

if __name__ == "__main__":
    app = create_app(
        os.environ["QUILL_DB_DSN"],
        Path(os.environ["QUILL_VERIFY_PEM"]).read_bytes(),
        os.environ["QUILL_ISSUER"],
        os.environ["QUILL_AUDIENCE"],
    )
    app.run(host="127.0.0.1", port=5059)
