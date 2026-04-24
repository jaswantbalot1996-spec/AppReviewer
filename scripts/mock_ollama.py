#!/usr/bin/env python3
import json
from http.server import HTTPServer, BaseHTTPRequestHandler


class MockHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path.startswith('/api/generate'):
            length = int(self.headers.get('content-length', 0))
            body = self.rfile.read(length).decode('utf-8')
            # Return a simple predictable response: themes empty, summary stub
            resp_obj = {
                "response": json.dumps({
                    "themes": [
                        {"name":"UI","description":"UI polish","count":3,"quotes":["Nice UI","Good UI"],"action_ideas":["Polish header","Adjust spacing"]}
                    ],
                    "summary": "Mock summary"
                })
            }
            resp = json.dumps(resp_obj).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)
        else:
            self.send_response(404)
            self.end_headers()


def run(host='127.0.0.1', port=11434):
    server = HTTPServer((host, port), MockHandler)
    print(f"Mock Ollama server running at http://{host}:{port}/api/generate")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('Stopping mock server')
        server.server_close()


if __name__ == '__main__':
    run()
