"""Local test server that copes with many parallel requests"""
import sys,functools
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
class S(ThreadingHTTPServer): request_queue_size=128;daemon_threads=True
class H(SimpleHTTPRequestHandler):
    extensions_map={**SimpleHTTPRequestHandler.extensions_map,'.js':'text/javascript','.glz':'application/octet-stream'}
    def log_message(s,*a): pass
    def end_headers(s): s.send_header('Cache-Control','no-cache');super().end_headers()
S(('127.0.0.1',int(sys.argv[1])),functools.partial(H,directory=sys.argv[2])).serve_forever()
