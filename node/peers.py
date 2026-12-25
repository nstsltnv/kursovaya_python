import os
import socket
from urllib.parse import urlsplit


def addresses(name):
    try:
        return set(socket.gethostbyname_ex(name)[2])
    except socket.gaierror:
        return set()


def get_peers():
    # У всех нод один сетевой псевдоним в Docker. Свой адрес убираем.
    own = addresses(socket.gethostname())
    peer = os.environ["IPFS_PEER"].rstrip("/")
    parts = urlsplit(peer)
    known = addresses(parts.hostname)
    others = addresses("ipfs-peers") - own - known
    peers = [peer] if known - own else []
    peers.extend(f"http://{ip}:{parts.port or 80}" for ip in sorted(others))
    return peers
