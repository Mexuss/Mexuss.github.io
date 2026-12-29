"""Serve the reader from an absolute directory and open the correct URL."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import threading
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
PREVIEW = ROOT / 'local-preview'


def main():
    if not (PREVIEW / 'index.html').is_file():
        raise SystemExit(f'Prévia não encontrada: execute publicar.cmd primeiro ({PREVIEW}).')
    shutil.copy2(ROOT / 'public' / 'announcements.txt', PREVIEW / 'announcements.txt')
    handler = partial(SimpleHTTPRequestHandler, directory=str(PREVIEW))
    # Let the OS choose a free port, avoiding another server on port 8000.
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
        url = f'http://127.0.0.1:{server.server_port}/'
        print(f'Leitor: {url}', flush=True)
        print('Mantenha esta janela aberta. Ctrl+C para encerrar.', flush=True)
        threading.Timer(0.5, webbrowser.open, args=(url,)).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
