"""Preview the site on this computer, rebuilt when a file of ``src/`` has changed.

Usage: ``python3 serve.py [port]``, then reload the page in the browser after each change.
"""

import sys
from functools import partial
from http.server import HTTPServer, SimpleHTTPRequestHandler

import build

OUTPUT = build.ROOT / "dist"


def source_state() -> dict[str, int]:
    """Return the modification time of every source file."""
    return {str(path): path.stat().st_mtime_ns for path in build.SOURCE.rglob("*") if path.is_file()}


class PreviewHandler(SimpleHTTPRequestHandler):
    """Serve ``dist/``, after a build when the sources have changed."""

    built: dict[str, int] | None = None

    def do_GET(self) -> None:
        """Rebuild if needed, then send the file."""
        state = source_state()
        if state != PreviewHandler.built:
            try:
                build.build(OUTPUT)
            except (build.BuildError, KeyError, ValueError) as error:
                self.log_error("Build failed: %r", error)
                message = f"Build failed:\n{error!r}".encode()
                self.send_response(500)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Length", str(len(message)))
                self.end_headers()
                self.wfile.write(message)
                return
            PreviewHandler.built = state
        super().do_GET()

    def end_headers(self) -> None:
        """Keep the browser from showing an old version."""
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8100
    # one request at a time: no request reads dist/ during a build
    with HTTPServer(("127.0.0.1", port), partial(PreviewHandler, directory=str(OUTPUT))) as server:
        print(f"Preview: http://127.0.0.1:{port}/fr/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
