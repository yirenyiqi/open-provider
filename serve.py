"""Serve the public catalogue over loopback without exposing the repository."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
PUBLIC = {"/", "/index.html", "/app.js", "/style.css", "/tokens.css",
          "/data/models.json", "/data/subscriptions.json", "/prices.html", "/llms.txt"}


class CatalogueHandler(SimpleHTTPRequestHandler):
    def send_head(self):
        if urlsplit(self.path).path not in PUBLIC:
            self.send_error(404)
            return None
        return super().send_head()


if __name__ == "__main__":
    address = ("127.0.0.1", 8266)
    handler = partial(CatalogueHandler, directory=ROOT)
    with ThreadingHTTPServer(address, handler) as server:
        print(f"OpenProvider · http://{address[0]}:{address[1]}/", flush=True)
        server.serve_forever()
