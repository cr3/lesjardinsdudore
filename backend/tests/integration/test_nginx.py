"""Integration tests for the nginx service."""

import socket
import ssl

from hamcrest import assert_that, has_entries, has_properties, starts_with

from lesjardinsdudore.http import HTTPSession


def test_nginx_redirects_http_to_https(nginx_service):
    """The nginx service should redirect HTTP to HTTPS."""
    http_session = HTTPSession(f"http://{nginx_service.ip}/")
    response = http_session.get("/", allow_redirects=False)

    assert_that(response, has_properties(
        status_code=301,
        headers=has_entries(location=starts_with("https:")),
    ))


def test_nginx_serves_frontend(nginx_session):
    """The nginx service should serve the frontend over HTTPS, with the self-signed dev cert."""
    response = nginx_session.get("/")

    assert_that(response, has_properties(status_code=200))


def test_nginx_accepts_proxy_protocol(nginx_service):
    """The 8443 listener should serve requests that start with a PROXY protocol header."""
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    with socket.create_connection((nginx_service.ip, 8443), timeout=10) as sock:
        sock.sendall(b"PROXY TCP4 203.0.113.7 192.0.2.1 50000 8443\r\n")
        with context.wrap_socket(sock) as tls:
            tls.sendall(b"GET / HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n")
            status_line = tls.recv(1024).split(b"\r\n", 1)[0]

    assert status_line == b"HTTP/1.1 200 OK"
