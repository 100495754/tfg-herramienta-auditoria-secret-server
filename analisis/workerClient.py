"""
Cliente HTTP para comunicarse con el api_worker (Rust)

El módulo de análisis lo usa para solicitar deep-dives bajo demanda
cuando el riesgo preliminar de un log supera el umbral configurado
"""

import logging
import requests

from config import WORKER_RPC_URL

logger = logging.getLogger(__name__)

_TIMEOUT_SECONDS = 10


def fetch_deep_dive(secret_id: int) -> dict | None:
    """
    Llama a GET {WORKER_RPC_URL}/deep-dive/{secret_id}

    El api_worker obtiene el secreto de Delinea SS, lo cachea en MongoDB
    y devuelve metadata segura

    Devuelve dict si tiene éxito, o None si falla
    No lanza excepciones: el análisis no debe bloquearse por fallo del api_worker
    """
    try:
        secret_id = int(secret_id)
    except (TypeError, ValueError):
        logger.warning("Deep-dive omitido: secret_id inválido: %r", secret_id)
        return None

    if secret_id <= 0:
        logger.warning("Deep-dive omitido: secret_id no válido: %s", secret_id)
        return None


    url = f"{WORKER_RPC_URL}/deep-dive/{secret_id}"

    try:
        response = requests.get(
            url,
            timeout=_TIMEOUT_SECONDS,
            proxies={
                "http": None,
                "https": None,
            },
        )

        response.raise_for_status()

        try:
            metadata = response.json()
        except ValueError:
            logger.warning(
                "Respuesta no JSON del api_worker en deep-dive secret_id=%s: %s",
                secret_id,
                response.text[:300],
            )
            return None

        logger.info(
            "Deep-dive completado para secret_id=%s | name=%s | folder=%s",
            secret_id,
            metadata.get("name"),
            metadata.get("folderPath") or metadata.get("folder_path"),
        )

        return metadata

    except requests.exceptions.Timeout:
        logger.warning("Timeout en deep-dive para secret_id=%s url=%s", secret_id, url)
    except requests.exceptions.ConnectionError:
        logger.warning("No se pudo conectar al api_worker para deep-dive url=%s", url)
    except requests.exceptions.HTTPError as e:
        logger.warning(
            "api_worker devolvió error en deep-dive secret_id=%s: %s",
            secret_id,
            e,
        )
    except Exception:
        logger.exception("Error inesperado en deep-dive secret_id=%s", secret_id)

    return None
