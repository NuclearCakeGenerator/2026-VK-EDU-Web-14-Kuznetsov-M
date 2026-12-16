import json
from pathlib import Path
from urllib.parse import parse_qs

SAMPLE = Path(__file__).resolve().parent / "application" / "static" / "sample.html"
MAX_FORM_BYTES = 65536
HTML = "text/html; charset=utf-8"
JSON = "application/json; charset=utf-8"


def respond(start_response, status, content_type, body):
    start_response(status, [
        ("Content-Type", content_type),
        ("Content-Length", str(len(body))),
    ])
    return [body]


def benchmark_document():
    rows = "\n".join(
        f"<li>Test document entry {number:02d} for nginx and Gunicorn.</li>"
        for number in range(1, 65)
    )
    return (
        '<!doctype html>\n<html lang="en">\n<head><meta charset="utf-8">'
        '<title>Benchmark</title></head>\n<body>\n'
        f'<h1>Benchmark</h1>\n<ul>\n{rows}\n</ul>\n</body>\n</html>\n'
    ).encode()


def show_parameters(environ, start_response):
    get = parse_qs(environ.get("QUERY_STRING", ""), keep_blank_values=True)
    post = {}
    if environ["REQUEST_METHOD"] == "POST":
        try:
            size = int(environ.get("CONTENT_LENGTH") or 0)
        except ValueError:
            size = -1
        if size < 0:
            return respond(start_response, "400 Bad Request", JSON, b'{"error":"Invalid length"}')
        if size > MAX_FORM_BYTES:
            return respond(start_response, "413 Content Too Large", JSON, b'{"error":"Form too large"}')
        content_type = environ.get("CONTENT_TYPE", "").split(";", 1)[0].strip().lower()
        if size and content_type != "application/x-www-form-urlencoded":
            return respond(start_response, "415 Unsupported Media Type", JSON, b'{"error":"Expected a URL-encoded form"}')
        data = environ["wsgi.input"].read(size).decode("utf-8", errors="replace")
        post = parse_qs(data, keep_blank_values=True)
    body = json.dumps({"GET": get, "POST": post}, ensure_ascii=False, indent=2).encode()
    return respond(start_response, "200 OK", JSON, body)


def application(environ, start_response):
    path = environ["PATH_INFO"]
    method = environ["REQUEST_METHOD"]
    if path == "/" and method in {"GET", "POST"}:
        return show_parameters(environ, start_response)
    if path in {"/sample.html", "/benchmark/dynamic/", "/benchmark/cached/"} and method == "GET":
        body = SAMPLE.read_bytes() if path == "/sample.html" else benchmark_document()
        return respond(start_response, "200 OK", HTML, body)
    return respond(start_response, "404 Not Found", JSON, b'{"error":"Not found"}')
