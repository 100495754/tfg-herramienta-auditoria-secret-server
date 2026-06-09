#!/usr/bin/env python3
"""
Script de prueba para el módulo de análisis.
Envía logs JSON directamente al motor de análisis (puerto TCP 9000)
para verificar que blacklist, whitelist y reglas dinámicas funcionan.

Uso:
  python test_detection.py                    # ejecuta todos los tests
  python test_detection.py --case blacklist   # solo un caso
  python test_detection.py --host 127.0.0.1 --port 9000
"""
import argparse
import json
import socket
import time
from datetime import datetime, timezone

HOST = "127.0.0.1"
PORT = 9000


def send_log(log: dict, host: str = HOST, port: int = PORT) -> None:
    payload = json.dumps(log) + "\n"
    with socket.create_connection((host, port), timeout=5) as sock:
        sock.sendall(payload.encode("utf-8"))
    print(f"  -> Enviado | actor={log['actor']['name']} ip={log['actor']['ip']} action={log['event']['action']}")


def now_iso(offset_hours: int = 0) -> str:
    from datetime import timedelta
    dt = datetime.now(timezone.utc)
    if offset_hours:
        dt = dt.replace(hour=(dt.hour + offset_hours) % 24)
    return dt.strftime("%Y-%m-%dT%H:%M:%S.000Z")


# ---------------------------------------------------------------------------
# Plantilla base de log
# ---------------------------------------------------------------------------
def make_log(actor_name: str, actor_ip: str, action: str,
             resource_name: str = "test-secret",
             resource_type: str = "secret",
             severity: int = 2,
             timestamp: str | None = None) -> dict:
    return {
        "timestamp": timestamp or now_iso(),
        "actor": {"name": actor_name, "ip": actor_ip},
        "event": {
            "action": action,
            "code": "1000",
            "category": "SecretAccess",
            "severity": severity,
        },
        "resource": {"name": resource_name, "type": resource_type},
    }


# ---------------------------------------------------------------------------
# Casos de prueba
# ---------------------------------------------------------------------------

CASES = {}


def case(name):
    def decorator(fn):
        CASES[name] = fn
        return fn
    return decorator


@case("blacklist_ip")
def test_blacklist_ip(host, port):
    """
    Espera: risk_score = 1.0 → alerta creada.
    Configurar en frontend → Blacklist → añadir IP: 10.99.99.99
    """
    print("\n[TEST] Blacklist por IP")
    print("  Prerrequisito frontend: Blacklist > añadir IP '10.99.99.99'")
    log = make_log(
        actor_name="hacker",
        actor_ip="10.99.99.99",
        action="SecretView",
        resource_name="prod-db-password",
    )
    send_log(log, host, port)


@case("blacklist_user")
def test_blacklist_user(host, port):
    """
    Espera: risk_score = 1.0 → alerta creada.
    Configurar en frontend → Blacklist → añadir USER: bad.actor
    """
    print("\n[TEST] Blacklist por usuario")
    print("  Prerrequisito frontend: Blacklist > añadir USER 'bad.actor'")
    log = make_log(
        actor_name="bad.actor",
        actor_ip="192.168.1.200",
        action="SecretView",
        resource_name="finance-creds",
    )
    send_log(log, host, port)


@case("whitelist_ip")
def test_whitelist_ip(host, port):
    """
    Espera: risk_score = 0.0 → NO se crea alerta aunque sea fuera de horario.
    Configurar en frontend → Whitelist → añadir IP: 10.0.0.1
    """
    print("\n[TEST] Whitelist por IP (log fuera de horario)")
    print("  Prerrequisito frontend: Whitelist > añadir IP '10.0.0.1'")
    # Forzamos timestamp a las 3:00 AM para que el check de horario lo penalizaría
    log = make_log(
        actor_name="monitor-bot",
        actor_ip="10.0.0.1",
        action="Heartbeat",
        timestamp="2025-06-15T03:00:00.000Z",
    )
    send_log(log, host, port)


@case("whitelist_user")
def test_whitelist_user(host, port):
    """
    Espera: risk_score = 0.0 → NO se crea alerta.
    Configurar en frontend → Whitelist → añadir USER: svc.backup
    """
    print("\n[TEST] Whitelist por usuario")
    print("  Prerrequisito frontend: Whitelist > añadir USER 'svc.backup'")
    log = make_log(
        actor_name="svc.backup",
        actor_ip="172.16.0.50",
        action="SecretView",
        resource_name="backup-key",
        timestamp="2025-06-15T02:00:00.000Z",  # madrugada
    )
    send_log(log, host, port)


@case("rule_action")
def test_rule_action(host, port):
    """
    Espera: risk_score >= 0.8 (la regla) → alerta creada.
    Configurar en frontend → Reglas → nueva regla:
      Nombre:         Acceso masivo a secretos de producción
      Campo:          event.action
      Operador:       ==
      Valor:          BulkExport
      Risk score:     0.8
    """
    print("\n[TEST] Regla dinámica: event.action == BulkExport")
    print("  Prerrequisito frontend: Reglas > crear regla 'event.action == BulkExport' risk=0.8")
    log = make_log(
        actor_name="john.doe",
        actor_ip="192.168.1.55",
        action="BulkExport",
        resource_name="all-secrets",
    )
    send_log(log, host, port)


@case("rule_ip_in_list")
def test_rule_ip_in_list(host, port):
    """
    Espera: risk_score >= 0.6 → alerta creada.
    Configurar en frontend → Reglas → nueva regla:
      Nombre:         IPs sospechosas conocidas
      Campo:          actor.ip
      Operador:       in
      Valor:          ["203.0.113.5", "198.51.100.10", "10.200.200.1"]
      Risk score:     0.6
    """
    print("\n[TEST] Regla dinámica: actor.ip in lista de IPs sospechosas")
    print('  Prerrequisito frontend: Reglas > crear regla actor.ip in ["203.0.113.5","198.51.100.10","10.200.200.1"] risk=0.6')
    log = make_log(
        actor_name="unknown.user",
        actor_ip="10.200.200.1",
        action="SecretView",
        resource_name="root-credentials",
    )
    send_log(log, host, port)


@case("rule_resource_contains")
def test_rule_resource_contains(host, port):
    """
    Espera: risk_score >= 0.7 → alerta creada.
    Configurar en frontend → Reglas → nueva regla:
      Nombre:         Acceso a secretos de producción
      Campo:          resource.name
      Operador:       contains_any
      Valor:          ["prod", "production", "prd"]
      Risk score:     0.7
    """
    print("\n[TEST] Regla dinámica: resource.name contains_any ['prod','production','prd']")
    print("  Prerrequisito frontend: Reglas > crear regla resource.name contains_any ['prod','production','prd'] risk=0.7")
    log = make_log(
        actor_name="alice",
        actor_ip="192.168.5.10",
        action="SecretView",
        resource_name="prod-database-root",
    )
    send_log(log, host, port)


@case("outside_hours")
def test_outside_hours(host, port):
    """
    Espera: risk_score = 0.5 (solo horario, sin reglas) → posible alerta.
    No requiere configuración adicional en el frontend.
    """
    print("\n[TEST] Fuera de horario (sin reglas ni listas)")
    print("  No requiere configuración adicional.")
    log = make_log(
        actor_name="normal.user",
        actor_ip="192.168.1.1",
        action="SecretView",
        timestamp="2025-06-15T03:30:00.000Z",  # 3:30 AM
    )
    send_log(log, host, port)


@case("clean")
def test_clean(host, port):
    """
    Espera: risk_score bajo (solo ML) → probablemente sin alerta.
    Log completamente normal, en horario laboral, sin matchear nada.
    """
    print("\n[TEST] Log limpio (horario laboral, sin coincidencias)")
    log = make_log(
        actor_name="normal.user",
        actor_ip="192.168.1.1",
        action="SecretView",
        timestamp="2025-06-16T10:00:00.000Z",  # lunes 10:00
    )
    send_log(log, host, port)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Test del motor de análisis")
    parser.add_argument("--host", default=HOST)
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument(
        "--case",
        choices=list(CASES.keys()) + ["all"],
        default="all",
        help="Caso a ejecutar (default: all)",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.5,
        help="Segundos entre envíos (default: 0.5)",
    )
    args = parser.parse_args()

    cases_to_run = CASES.items() if args.case == "all" else [(args.case, CASES[args.case])]

    print(f"Motor de análisis en {args.host}:{args.port}")
    print("Comprueba los logs del motor y la colección 'alerts' en MongoDB después de cada envío.\n")

    for name, fn in cases_to_run:
        try:
            fn(args.host, args.port)
        except ConnectionRefusedError:
            print(f"  [ERROR] No se pudo conectar a {args.host}:{args.port}. ¿Está arrancado el motor?")
            break
        except Exception as e:
            print(f"  [ERROR] {e}")
        time.sleep(args.delay)

    print("\nEnvíos completados.")


if __name__ == "__main__":
    main()
