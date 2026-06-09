import time

import httpx

from api.schemas.health import HealthResponse, InternalServiceHealth, ResourceStatus
from api.services.tcp_status_client import TcpStatusClient
from api.services.connect_mongo import ConexionMongo
from config import MONGO_HOST, MONGO_PORT


class HealthService:
    def __init__(
        self,
        rust_host: str,
        rust_port: int,
        python_host: str,
        python_port: int,
        worker_rpc_url: str = "http://localhost:9200",
        timeout_seconds: float = 2.0,
    ):
        # Guarda los destinos de health-check que se consultan en cada llamada.
        self.rust_host = rust_host
        self.rust_port = rust_port
        self.python_host = python_host
        self.python_port = python_port
        self.worker_rpc_url = worker_rpc_url
        self.client = TcpStatusClient(timeout_seconds=timeout_seconds)

    def get_health(self) -> HealthResponse:
        # Consulta todos los servicios y calcula un estado global.
        rust_service = self._check_tcp_service(
            service_name="rust",
            host=self.rust_host,
            port=self.rust_port,
        )

        python_service = self._check_tcp_service(
            service_name="python",
            host=self.python_host,
            port=self.python_port,
        )

        mongo_service = self._check_mongo()

        api_worker_service = self._check_http_service(
            url=self.worker_rpc_url,
            service_name="api_worker",
        )

        services = {
            "rust": rust_service,
            "python": python_service,
            "mongo": mongo_service,
            "api_worker": api_worker_service,
        }

        global_status = self._calculate_global_health(services)

        return HealthResponse(
            status=global_status,
            services=services,
        )

    def _check_tcp_service(self, service_name: str, host: str, port: int) -> InternalServiceHealth:
        # Habla con servicios internos que exponen estado por TCP simple.
        result = self.client.get_status(host, port)

        if result["status"] == "down":
            return InternalServiceHealth(
                name=service_name,
                host=host,
                port=port,
                status="down",
                detail=result["detail"],
                latency_ms=result["latency_ms"],
                source=None,
                timestamp=None,
                metrics=None,
            )

        payload = result["payload"] or {}
        status_block = payload.get("status") or {}

        metrics = None
        if status_block:
            metrics = ResourceStatus(
                cpu_percent=float(status_block.get("cpu_percent", 0.0)),
                ram_percent=float(status_block.get("ram_percent", 0.0)),
                disk_percent=float(status_block.get("disk_percent", 0.0)),
            )

        return InternalServiceHealth(
            name=service_name,
            host=host,
            port=port,
            status="ok",
            detail="Estado obtenido correctamente",
            latency_ms=result["latency_ms"],
            source=payload.get("source"),
            timestamp=payload.get("timestamp"),
            metrics=metrics,
        )

    def _check_http_service(self, url: str, service_name: str) -> InternalServiceHealth:
        # Comprueba servicios que ofrecen endpoint HTTP /health.
        start = time.perf_counter()
        try:
            with httpx.Client(timeout=2.0) as client:
                response = client.get(f"{url}/health")
                response.raise_for_status()
            latency_ms = round((time.perf_counter() - start) * 1000, 2)
            data = response.json()
            return InternalServiceHealth(
                name=service_name,
                url=url,
                status="ok",
                detail="Respuesta OK",
                latency_ms=latency_ms,
                last_sync=data.get("last_sync"),
            )
        except Exception as e:
            latency_ms = round((time.perf_counter() - start) * 1000, 2)
            return InternalServiceHealth(
                name=service_name,
                url=url,
                status="down",
                detail=str(e),
                latency_ms=latency_ms,
            )

    def _check_mongo(self) -> InternalServiceHealth:
        # Usa ping para validar conexion real con MongoDB.
        start = time.perf_counter()
        try:
            db = ConexionMongo().database
            db.command("ping")
            latency_ms = round((time.perf_counter() - start) * 1000, 2)
            return InternalServiceHealth(
                name="mongo",
                host=MONGO_HOST,
                port=MONGO_PORT,
                status="ok",
                detail="Ping correcto",
                latency_ms=latency_ms,
            )
        except Exception as e:
            latency_ms = round((time.perf_counter() - start) * 1000, 2)
            return InternalServiceHealth(
                name="mongo",
                host=MONGO_HOST,
                port=MONGO_PORT,
                status="down",
                detail=str(e),
                latency_ms=latency_ms,
            )

    @staticmethod
    def _calculate_global_health(services: dict[str, InternalServiceHealth]) -> str:
        # Resume los estados individuales en ok, degraded o down.
        statuses = [service.status for service in services.values()]

        if all(status == "ok" for status in statuses):
            return "ok"

        if all(status == "down" for status in statuses):
            return "down"

        return "degraded"
