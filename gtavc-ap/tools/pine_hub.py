"""Let several programs share PCSX2's PINE link, which accepts only one: pine_hub.py [listen port] [PCSX2's port]

Handy while making a world: the client stays connected while you look at memory with another tool.
Point every program at the listen port. Each request is passed on whole, one at a time.
Open the WALL-E client without an .apwalle file and type /pine <listen port>: with a file it would move PCSX2 there too."""
import argparse
import socket
import struct
import threading
import time


def read_frame(link: socket.socket) -> bytes:
    data = b""
    size = 4
    while len(data) < size:
        part = link.recv(size - len(data))
        if not part:
            raise ConnectionError("closed")
        data += part
        if len(data) == 4 and size == 4:
            size, = struct.unpack("<I", data)
    return data


class Hub:
    def __init__(self, listen: int, target: int) -> None:
        self.target, self.link, self.lock = target, None, threading.Lock()
        self.server = socket.create_server(("127.0.0.1", listen))

    def ask(self, request: bytes) -> bytes:
        with self.lock:
            try:
                if not self.link:
                    self.link = socket.create_connection(("127.0.0.1", self.target), 2)
                    self.link.settimeout(10)
                self.link.sendall(request)
                return read_frame(self.link)
            except OSError:
                if self.link:
                    self.link.close()
                self.link = None
                raise

    def serve(self, program: socket.socket) -> None:
        with program:
            try:
                while True:
                    program.sendall(self.ask(read_frame(program)))
            except OSError:
                pass  # the program or PCSX2 has gone; the program connects again when it wants to

    def run(self) -> None:
        while True:
            program, _ = self.server.accept()
            try:  # behave like PCSX2 itself: no game program, no connection
                with self.lock:
                    if not self.link:
                        self.link = socket.create_connection(("127.0.0.1", self.target), 2)
                        self.link.settimeout(10)
            except OSError:
                program.close()
                continue
            threading.Thread(target=self.serve, args=(program,), daemon=True).start()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("listen", nargs="?", type=int, default=28012)
    parser.add_argument("target", nargs="?", type=int, default=28011)
    options = parser.parse_args()
    print(f"Programs connect to {options.listen}, PCSX2 is on {options.target}.", flush=True)
    threading.Thread(target=Hub(options.listen, options.target).run, daemon=True).start()
    while True:
        time.sleep(1)
