import socket, sys, pathlib
HOST = "127.0.0.1"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 9666
code = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
s = socket.create_connection((HOST, PORT), timeout=300)
s.sendall(code.encode("utf-8") + b"<END>")
buf = b""
while not buf.endswith(b"<END>"):
    chunk = s.recv(65536)
    if not chunk:
        break
    buf += chunk
print(buf[:-5].decode("utf-8", "replace"))
