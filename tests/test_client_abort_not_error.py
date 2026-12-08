"""A browser closing its connection to a local server (WinError 10053) is not a server error (2026-12-08)."""
import socket
import threading
import time
import urllib.request

from backend.app.verification import execution_check

SEP = "-" * 40
ABORT = (f"{SEP}\nException occurred during processing of request from ('127.0.0.1', 51234)\n"
         "Traceback (most recent call last):\n"
         '  File "socketserver.py", line 697, in process_request_thread\n'
         "ConnectionAbortedError: [WinError 10053] An established connection was aborted by the software in your "
         f"host machine\n{SEP}\n")
REAL = ("Traceback (most recent call last):\n  File \"app.py\", line 3, in <module>\n"
        "ZeroDivisionError: division by zero\n")


def test_client_abort_block_is_not_error_text():
    res = execution_check.verify("python -m http.server 8123", True,
                                 "Serving HTTP on :: port 8123\n" + ABORT, background=True)
    assert not any(f.code == "RUN_ERROR_TEXT" for f in res.findings)


def test_real_traceback_after_an_abort_is_still_found():
    res = execution_check.verify("python app.py", True, ABORT + REAL + "exit_code=0")
    assert any(f.code == "RUN_ERROR_TEXT" for f in res.findings)


def test_frame_proxy_uses_the_quiet_server():
    from backend.app import frame_proxy, preview_server
    # a site that answers, then a client that hangs up before reading: no traceback from the proxy
    site = preview_server.QuietHTTPServer(("127.0.0.1", 0), preview_server._Handler)
    threading.Thread(target=site.serve_forever, daemon=True).start()
    try:
        url = frame_proxy.frame_url(f"http://localhost:{site.server_address[1]}/", set())
        srv = next(iter(frame_proxy._SERVERS.values()))
        assert isinstance(srv, preview_server.QuietHTTPServer)
        port = int(url.split(":")[2].split("/")[0])
        s = socket.create_connection(("127.0.0.1", port))
        s.sendall(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")
        s.close()
        time.sleep(0.3)
        urllib.request.urlopen(url, timeout=5).read()  # the proxy still serves after the hang-up
    except urllib.error.HTTPError:
        pass  # 404 from the site is fine: the proxy answered
    finally:
        frame_proxy.shutdown()
        site.shutdown()
