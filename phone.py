"""Optional LAN mode. Bind to one private network address only."""
import ipaddress
import os
import socket
import subprocess
import sys


def addresses():
    networks = [ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")]
    return sorted({ip for ip in socket.gethostbyname_ex(socket.gethostname())[2]
                   if any(ipaddress.ip_address(ip) in network for network in networks)})


if __name__ == "__main__":
    ips = addresses()
    if not ips:
        input("Connect to home Wi-Fi and restart. Press Enter to close.")
        sys.exit()
    print("Use only on trusted home Wi-Fi. Anyone on this network may access the app.")
    print("HTTP is unencrypted. Remove personal data first. Press Ctrl+C to stop.")
    for i, ip in enumerate(ips, 1):
        print(f"{i}. {ip}")
    choice = input("Enter the Wi-Fi address number to start sharing, or Enter to cancel: ").strip()
    if choice not in [str(i) for i in range(1, len(ips)+1)]:
        sys.exit()
    host = ips[int(choice)-1]
    print(f"Open http://{host}:8502 on your phone or scan the QR code in the app.", flush=True)
    os.environ["OFFERLENS_PHONE"] = host
    sys.exit(subprocess.call([sys.executable, "-m", "streamlit", "run", "app.py",
                              "--server.address", host, "--server.port", "8502",
                              "--browser.serverAddress", host, "--server.headless", "false"]))
