#!/usr/bin/env python3
import json
import os
from http.server import HTTPServer, SimpleHTTPRequestHandler


class DevHandler(SimpleHTTPRequestHandler):
    def do_POST(self):
        # Simple mocked API endpoints for UI testing
        if self.path == '/api/generate_excel':
            resp = {'download_url': '/output/mock_report.xlsx'}
            data = json.dumps(resp).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        elif self.path == '/api/send_mail':
            resp = {'ok': True}
            data = json.dumps(resp).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        elif self.path == '/api/run_weekly':
            # Call the real pipeline `run.main()` and return results.
            try:
                # Import the top-level `run` module from the repository root.
                # Use importlib to avoid attempting to import `run` from the
                # `scripts` package (which would fail because `run.py` is at
                # the project root).
                import importlib, sys, os

                # Ensure project root (parent of scripts/) is on sys.path
                project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
                if project_root not in sys.path:
                    sys.path.insert(0, project_root)

                run_module = importlib.import_module('run')

                # Run the main pipeline (this may call Ollama / write files)
                # Ensure the current working directory is the project root so
                # relative paths like `data/reviews_last8weeks.csv` resolve.
                old_cwd = os.getcwd()
                try:
                    os.chdir(project_root)
                    result = run_module.main()
                finally:
                    os.chdir(old_cwd)

                # Normalize result into response JSON
                if isinstance(result, dict):
                    resp = result.copy()
                else:
                    resp = {'ok': True}

                weekly = resp.get('weekly_out')
                if weekly:
                    resp['download_url'] = f"/output/{os.path.basename(weekly)}"

                data = json.dumps(resp).encode('utf-8')
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            except Exception as e:
                err = {'ok': False, 'error': str(e)}
                data = json.dumps(err).encode('utf-8')
                self.send_response(500)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)
        elif self.path == '/api/diag':
            # Return masked view of relevant env vars for debugging
            env = os.environ
            diag = {
                'SEND_EMAIL': env.get('SEND_EMAIL'),
                'SMTP_HOST': env.get('SMTP_HOST'),
                'SMTP_PORT': env.get('SMTP_PORT'),
                'SMTP_USER': True if env.get('SMTP_USER') else False,
                'FROM_ADDR': env.get('FROM_ADDR'),
                'RECIPIENT': env.get('RECIPIENT'),
            }
            data = json.dumps(diag).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        else:
            self.send_response(404)
            self.end_headers()

    def do_GET(self):
        # Handle GET requests for diagnostic endpoints
        if self.path == '/api/diag':
            # Return masked view of relevant env vars for debugging
            env = os.environ
            diag = {
                'SEND_EMAIL': env.get('SEND_EMAIL'),
                'SMTP_HOST': env.get('SMTP_HOST'),
                'SMTP_PORT': env.get('SMTP_PORT'),
                'SMTP_USER': True if env.get('SMTP_USER') else False,
                'FROM_ADDR': env.get('FROM_ADDR'),
                'RECIPIENT': env.get('RECIPIENT'),
            }
            data = json.dumps(diag).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        else:
            super().do_GET()


def run(host='127.0.0.1', port=5500):
    web_dir = os.path.join(os.path.dirname(__file__), '..', 'frontend')
    web_dir = os.path.abspath(web_dir)
    os.chdir(web_dir)
    server = HTTPServer((host, port), DevHandler)
    print(f"Dev server running at http://{host}:{port}/index.html (serving {web_dir})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('Stopping dev server')
        server.server_close()


if __name__ == '__main__':
    run()
