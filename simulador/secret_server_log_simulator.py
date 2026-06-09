#!/usr/bin/env python3
"""
Simulador de Delinea Secret Server -> Syslog/CEF TCP.

Lee un fichero de logs CEF y envía una línea cada intervalo aleatorio
entre 0 y 20 segundos al recolector TCP (por defecto 127.0.0.1:5141).

Uso:
  python secret_server_log_simulator.py --file secret_server_logs_50000.log
  python secret_server_log_simulator.py --host 127.0.0.1 --port 5141 --min-delay 0 --max-delay 20
  python secret_server_log_simulator.py --loop --refresh-timestamps

Notas:
- Envía por TCP una línea terminada en '\n'.
- Puede refrescar el timestamp inicial Syslog y el campo rt=... para que
  los eventos parezcan "en tiempo real".
"""
from __future__ import annotations

import argparse
import random
import re
import socket
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ISO_PREFIX_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z")
RT_RE = re.compile(r"rt=[A-Z][a-z]{2}\s+\d{2}\s+\d{4}\s+\d{2}:\d{2}:\d{2}")

def fmt_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"

def fmt_rt(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%b %d %Y %H:%M:%S")

def refresh_timestamps(line: str) -> str:
    now = datetime.now(timezone.utc)
    event_time = now - timedelta(seconds=random.randint(0, 15))
    line = ISO_PREFIX_RE.sub(fmt_iso(now), line, count=1)
    line = RT_RE.sub("rt=" + fmt_rt(event_time), line, count=1)
    return line

def connect(host: str, port: int, timeout: float) -> socket.socket:
    sock = socket.create_connection((host, port), timeout=timeout)
    sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    return sock

def send_lines(args: argparse.Namespace) -> int:
    path = Path(args.file)
    if not path.exists():
        print(f"[ERROR] No existe el fichero: {path}", file=sys.stderr)
        return 2

    lines = [ln.rstrip("\n") for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not lines:
        print("[ERROR] El fichero de logs está vacío.", file=sys.stderr)
        return 2

    print(f"[INFO] Cargadas {len(lines)} líneas desde {path}")
    print(f"[INFO] Destino TCP: {args.host}:{args.port}")
    print(f"[INFO] Delay aleatorio entre {args.min_delay:.3f}s y {args.max_delay:.3f}s")
    print(f"[INFO] Loop: {'sí' if args.loop else 'no'} | Refresh timestamps: {'sí' if args.refresh_timestamps else 'no'}")

    sent = 0
    idx = 0
    sock = None

    while True:
        if idx >= len(lines):
            if args.loop:
                idx = 0
            else:
                break

        raw_line = lines[idx]
        idx += 1

        line = refresh_timestamps(raw_line) if args.refresh_timestamps else raw_line
        payload = (line + "\n").encode("utf-8")

        while True:
            try:
                if sock is None:
                    sock = connect(args.host, args.port, args.connect_timeout)
                    print("[INFO] Conexión TCP establecida.")
                sock.sendall(payload)
                sent += 1
                if args.verbose:
                    print(f"[SENT {sent}] {line}")
                elif sent % 100 == 0:
                    print(f"[INFO] Enviados {sent} logs...")
                break
            except (BrokenPipeError, ConnectionResetError, ConnectionRefusedError, TimeoutError, OSError) as exc:
                print(f"[WARN] Error enviando log: {exc}. Reintentando en {args.retry_delay}s...", file=sys.stderr)
                try:
                    if sock is not None:
                        sock.close()
                finally:
                    sock = None
                time.sleep(args.retry_delay)

        time.sleep(random.uniform(args.min_delay, args.max_delay))

    if sock is not None:
        sock.close()

    print(f"[INFO] Finalizado. Total enviados: {sent}")
    return 0

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Simulador TCP de logs Syslog/CEF de Secret Server")
    p.add_argument("--file", default="secret_server_logs_50000.log", help="Fichero con los logs CEF")
    p.add_argument("--host", default="127.0.0.1", help="Host destino del recolector")
    p.add_argument("--port", type=int, default=5141, help="Puerto destino del recolector TCP")
    p.add_argument("--min-delay", type=float, default=0.0, help="Retardo mínimo entre logs")
    p.add_argument("--max-delay", type=float, default=20.0, help="Retardo máximo entre logs")
    p.add_argument("--loop", action="store_true", help="Reinicia el fichero al llegar al final")
    p.add_argument("--refresh-timestamps", action="store_true", help="Actualiza timestamps antes de enviar")
    p.add_argument("--retry-delay", type=float, default=3.0, help="Retardo entre reintentos de conexión")
    p.add_argument("--connect-timeout", type=float, default=5.0, help="Timeout de conexión TCP")
    p.add_argument("--verbose", action="store_true", help="Imprime cada log enviado")
    return p

if __name__ == "__main__":
    parser = build_parser()
    args = parser.parse_args()

    if args.min_delay < 0 or args.max_delay < 0 or args.max_delay < args.min_delay:
        print("[ERROR] Los delays no son válidos.", file=sys.stderr)
        sys.exit(2)

    sys.exit(send_lines(args))
