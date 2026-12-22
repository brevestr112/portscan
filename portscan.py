import argparse
import socket
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed


def scan_port(host: str, port: int, timeout: float = 0.5) -> bool:
    """Возвращает True, если TCP-порт открыт."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(timeout)
        try:
            return s.connect_ex((host, port)) == 0
        except OSError:
            return False


def scan_range(host: str, start: int, end: int, workers: int, timeout: float):
    """Сканирует диапазон портов. Возвращает список открытых и время."""
    open_ports = []
    t0 = time.perf_counter()

    if workers <= 1:
        for port in range(start, end + 1):
            if scan_port(host, port, timeout):
                open_ports.append(port)
    else:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futures = {ex.submit(scan_port, host, port, timeout): port
                       for port in range(start, end + 1)}
            for fut in as_completed(futures):
                if fut.result():
                    open_ports.append(futures[fut])

    return sorted(open_ports), time.perf_counter() - t0


def main():
    ap = argparse.ArgumentParser(description="TCP port scanner (socket + threading)")
    ap.add_argument("host", help="IP или хост, например 127.0.0.1")
    ap.add_argument("-p", "--ports", default="1-1000", help="диапазон или список: 1-1000, 22,80,443")
    ap.add_argument("-t", "--threads", type=int, default=50, help="число потоков (по умолчанию 50)")
    ap.add_argument("--timeout", type=float, default=0.5, help="таймаут на порт, сек")
    ap.add_argument("--compare", action="store_true", help="сравнить 1 поток и N потоков")
    args = ap.parse_args()

    if "-" in args.ports:
        a, b = args.ports.split("-", 1)
        start, end = int(a), int(b)
    else:
        start, end = int(args.ports), int(args.ports)

    print(f"[*] Цель: {args.host}, порты {start}-{end}")

    if args.compare:
        print("[*] Сравнение: 1 поток vs {} потоков".format(args.threads))
        open1, t1 = scan_range(args.host, start, end, workers=1, timeout=args.timeout)
        print(f"    1 поток:      {t1:.2f} c, открыто: {open1}")
        openn, tn = scan_range(args.host, start, end, workers=args.threads, timeout=args.timeout)
        print(f"    {args.threads} потоков: {tn:.2f} c, открыто: {openn}")
        print(f"[+] Ускорение: {t1 / tn:.1f}x")
    else:
        open_ports, elapsed = scan_range(args.host, start, end, args.threads, args.timeout)
        print(f"[+] Открытые порты: {open_ports}")
        print(f"[+] Время: {elapsed:.2f} c, потоков: {args.threads}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[!] Прервано")
        sys.exit(1)