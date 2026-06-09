# Modulo `analisis`

Worker Python que recibe logs ya parseados, calcula riesgo y guarda el resultado en MongoDB. Combina reglas estaticas/dinamicas, whitelist/blacklist, modelo ML de Isolation Forest y enriquecimiento contextual mediante el `api_worker`.

## Papel dentro del sistema

El recolector envia eventos al puerto TCP del analizador. `analysisEngine.py` calcula un riesgo preliminar con reglas y ML; si supera el umbral configurado, solicita contexto PAM al `api_worker`, recalcula riesgo contextual y persiste el analisis en MongoDB. Si el riesgo final supera el umbral de alerta, crea un documento en `alerts`.

## Archivos y carpetas

- `analysisEngine.py`: punto de entrada del worker. Orquesta carga de configuracion, recepcion TCP, recarga periodica de reglas, analisis de logs, creacion de alertas y registro de estado del sistema.
- `config.py`: lectura de variables de entorno y constantes de colecciones, rutas de modelo/dataset, umbrales de deep-dive y alertas.
- `dataAccessLayer.py`: capa de acceso a MongoDB para leer reglas, listas, logs y guardar resultados.
- `dataPreprocessor.py`: transforma logs en vectores de caracteristicas para entrenamiento e inferencia.
- `mlDetector.py`: gestiona el modelo Isolation Forest, entrenamiento, carga/guardado y prediccion.
- `ruleBasedDetector.py`: aplica reglas de negocio, whitelist, blacklist y reglas dinamicas.
- `contextResolver.py`: resuelve contexto PAM desde la cache y, cuando procede, desde el `api_worker`.
- `contextualRiskEvaluator.py`: calcula riesgo adicional a partir de contexto PAM, como carpetas criticas, usuarios deshabilitados o passwords obsoletas.
- `workerClient.py`: cliente HTTP para pedir deep-dive al `api_worker`.
- `dataCalculator.py`: calculos agregados para estadisticas, tendencias y vistas de dashboard.
- `systemStatus.py`: obtiene metricas de CPU, RAM y disco.
- `pruebas.py`: utilidades/manual tests para validar datasets o poblar whitelist.
- `requirements.txt`: dependencias Python.
- `Dockerfile` y `compose.yml`: imagen y compose especifico del worker.
- `models/`: artefactos serializados del modelo y del preprocesador.
- `tests/`: suite de unit tests.
- `.env`: configuracion local del modulo.

## Configuracion relevante

Las variables se cargan desde `analisis/.env`. Las mas importantes son:

- `MONGO_URI`, `MONGO_DB_NAME` y nombres de colecciones.
- `ANALYSIS_TCP_HOST` y `ANALYSIS_TCP_PORT` para el listener TCP.
- `MODEL_PATH`, `PREPROCESSOR_PATH` y `DATASET_PATH`.
- `WORKER_RPC_URL` para llamar al `api_worker`.
- `DEEP_DIVE_RISK_THRESHOLD` y `ALERT_RISK_THRESHOLD`.

## Ejecucion

Desde `analisis`:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python analysisEngine.py
```

Con Docker, usando el compose del modulo:

```bash
docker compose -f compose.yml up --build
```

Ese compose espera que exista la red externa `tfg-net`. Para un arranque integrado suele ser mas comodo usar el `docker-compose.yml` de la raiz.

## Pruebas

Desde `analisis`:

```bash
python -m unittest discover -s tests
```

Tambien se pueden ejecutar pruebas concretas:

```bash
python -m unittest tests.test_rule_based_detector
python -m unittest tests.test_preprocessor
python -m unittest tests.test_ml_detector
python -m unittest tests.test_contextual_risk_evaluator
```

Las pruebas cubren reglas, preprocesado, detector ML y evaluacion contextual. Si se ejecutan fuera de Docker, conviene tener instaladas las dependencias de `requirements.txt`.
