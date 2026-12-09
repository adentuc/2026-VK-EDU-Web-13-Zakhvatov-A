import json
from pathlib import Path
from urllib.parse import parse_qs

SAMPLE = Path(__file__).resolve().parent / 'static' / 'sample.html'
MAX_BODY = 64 * 1024


def benchmark_page():
    paragraphs = '\n'.join(
        f'<p>AskSpace benchmark paragraph {number:02d}. This is a sample document.</p>'
        for number in range(1, 61)
    )
    return f'''<!doctype html>
<html lang="en">
<meta charset="utf-8">
<title>AskSpace benchmark</title>
<h1>AskSpace benchmark</h1>
{paragraphs}
</html>
'''.encode('utf-8')


def respond(start_response, status, body, content_type='application/json; charset=utf-8'):
    start_response(status, [('Content-Type', content_type), ('Content-Length', str(len(body)))])
    return [body]


def application(environ, start_response):
    method = environ['REQUEST_METHOD']
    path = environ.get('PATH_INFO', '/')
    if path == '/sample.html' and method == 'GET':
        try:
            body = SAMPLE.read_bytes()
        except FileNotFoundError:
            return respond(start_response, '404 Not Found', b'{"error": "Run collectstatic first"}')
        return respond(start_response, '200 OK', body, 'text/html; charset=utf-8')
    if path == '/benchmark/' and method == 'GET':
        return respond(start_response, '200 OK', benchmark_page(), 'text/html; charset=utf-8')
    if path != '/':
        return respond(start_response, '404 Not Found', b'{"error": "Not found"}')
    if method not in ('GET', 'POST'):
        return respond(start_response, '405 Method Not Allowed', b'{"error": "Use GET or POST"}')

    params = {'GET': parse_qs(environ.get('QUERY_STRING', ''), keep_blank_values=True), 'POST': {}}
    if method == 'POST':
        try:
            length = int(environ.get('CONTENT_LENGTH') or 0)
            if length < 0:
                raise ValueError('negative content length')
        except ValueError:
            return respond(start_response, '400 Bad Request', b'{"error": "Invalid content length"}')
        if length > MAX_BODY:
            return respond(start_response, '413 Payload Too Large', b'{"error": "Payload too large"}')
        content_type = environ.get('CONTENT_TYPE', '').partition(';')[0].strip().lower()
        if length and content_type != 'application/x-www-form-urlencoded':
            return respond(start_response, '415 Unsupported Media Type', b'{"error": "Use form-urlencoded"}')
        try:
            data = environ['wsgi.input'].read(length).decode('utf-8')
        except UnicodeDecodeError:
            return respond(start_response, '400 Bad Request', b'{"error": "Expected UTF-8"}')
        params['POST'] = parse_qs(data, keep_blank_values=True)
    return respond(start_response, '200 OK', json.dumps(params, ensure_ascii=False, indent=2).encode('utf-8'))
