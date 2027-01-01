"""Serves a copy of the page with the map data of another folder. serve_test.py port page_folder data_folder"""
import sys,os
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler as H
port,web,data=int(sys.argv[1]),*map(os.path.abspath,sys.argv[2:4])
class S(H):
    protocol_version='HTTP/1.1'
    def translate_path(s,p):
        s.directory=web;q=super().translate_path(p);d=os.path.join(web,'data')
        return data+q[len(d):] if q.startswith(d+os.sep) else q
    def end_headers(s): s.send_header('Cache-Control','no-cache');super().end_headers()
    def log_message(s,*a): pass
ThreadingHTTPServer(('127.0.0.1',port),S).serve_forever()
