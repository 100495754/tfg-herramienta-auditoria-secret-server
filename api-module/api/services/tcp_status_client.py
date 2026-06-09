import json
import socket
import time


class TcpStatusClient:
    def __init__(self, timeout_seconds: float = 2.0):
        # Timeout corto para que /health no se quede bloqueado.
        self.timeout_seconds = timeout_seconds

    def get_status(self, host: str, port: int) -> dict:
        # Pide estado a un servicio TCP con el comando GET_STATUS.
        start = time.perf_counter()

        try:
            with socket.create_connection((host, port), timeout=self.timeout_seconds) as sock:
                sock.settimeout(self.timeout_seconds)
                sock.sendall(b"GET_STATUS\n")

                data = self._readline(sock)
                latency_ms = round((time.perf_counter() - start) * 1000, 2)

                payload = json.loads(data)

                return {
                    "status": "ok",
                    "detail": "Servicio accesible",
                    "latency_ms": latency_ms,
                    "payload": payload,
                }

        except socket.timeout:
            return {
                "status": "down",
                "detail": f"Timeout al conectar o leer respuesta de {host}:{port}",
                "latency_ms": None,
                "payload": None,
            }
        except ConnectionRefusedError:
            return {
                "status": "down",
                "detail": f"Conexión rechazada por {host}:{port}",
                "latency_ms": None,
                "payload": None,
            }
        except json.JSONDecodeError:
            return {
                "status": "down",
                "detail": f"Respuesta JSON inválida desde {host}:{port}",
                "latency_ms": None,
                "payload": None,
            }
        except OSError as e:
            return {
                "status": "down",
                "detail": f"Error de conexión con {host}:{port}: {str(e)}",
                "latency_ms": None,
                "payload": None,
            }

    def _readline(self, sock: socket.socket) -> str:
        # Lee hasta salto de linea para cerrar el mensaje JSON.
        chunks = []

        while True:
            chunk = sock.recv(4096)
            if not chunk:
                break

            chunks.append(chunk)

            if b"\n" in chunk:
                break

        data = b"".join(chunks).decode("utf-8").strip()
        return data
