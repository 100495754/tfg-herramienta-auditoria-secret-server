import logging
import numpy as np
import json
import pickle
import os
from sklearn.ensemble import IsolationForest
from datetime import datetime, timezone
from dataPreprocessor import DataPreprocessor
from config import MODEL_PATH

logger = logging.getLogger(__name__)

SUPPORTED_MODELS = {
    "isolation_forest": lambda: IsolationForest(contamination=0.08, random_state=42, n_estimators=100),
    # Punto de extension para otros detectores.
    # "lof": lambda: LocalOutlierFactor(n_neighbors=20, contamination=0.08),
}

class MLDetector:
    def __init__(self):
        """Carga el modelo persistido si existe o deja el detector en modo neutro"""
        self.model = None
        self.model_name = "isolation_forest"
        if os.path.exists(MODEL_PATH):
            try:
                with open(MODEL_PATH, "rb") as f:
                    self.model = pickle.load(f)
                logger.info("Modelo cargado desde %s", MODEL_PATH)
            except Exception:
                logger.warning("No se pudo cargar el modelo desde %s", MODEL_PATH)
        else:
            logger.info("MLDetector inicializado sin modelo (pendiente de entrenamiento).")

    def train_model(self, vectores, logs_crudos, model_name: str = "isolation_forest"):
        """
        Entrena el modelo y evalúa sobre un conjunto de validación.

        Los vectores alimentan el modelo y los logs crudos se conservan para
        inspeccionar ejemplos de anomalias durante la validacion.
        """
        if model_name not in SUPPORTED_MODELS:
            raise ValueError(f"Modelo desconocido: '{model_name}'. Disponibles: {list(SUPPORTED_MODELS)}")
        self.model_name = model_name

        contamination = 0.08
        n_estimators = 100

        Xtrain = np.array(vectores)

        # Se reserva una franja para validar el comportamiento del modelo.
        train_size = int(0.6 * len(Xtrain))
        val_size = int(0.2 * len(Xtrain))

        X_train = Xtrain[:train_size]
        X_val = Xtrain[train_size:train_size + val_size]

        logs_val = logs_crudos[train_size:train_size + val_size]

        modelo = SUPPORTED_MODELS[model_name]()
        
        logger.info(f"Entrenando con {len(X_train)} vectores...")
        modelo.fit(X_train)

        logger.info(f"Prediciendo sobre {len(X_val)} vectores de validación...")
        predicciones = modelo.predict(X_val)
        puntuaciones = modelo.decision_function(X_val)

        # Resumen simple para dejar trazabilidad del entrenamiento.
        anomalias_count = 0
        normales_count = 0

        for i, evento in enumerate(X_val):
            es_anomalia = predicciones[i] == -1
            score = puntuaciones[i]
            
            if es_anomalia:
                anomalias_count += 1
                print(f"\nANOMALÍA DETECTADA (Score: {score:.4f})")
                # Imprimimos el JSON original bien formateado
                print(json.dumps(logs_val[i], indent=2, default=str))
                print("-" * 60)
            else:
                normales_count += 1
                
        # Imprimimos la tabla resumen
        print("\n" + "="*50)
        print("TABLA RESUMEN DE DETECCIÓN (Conjunto Validación)")
        print("="*50)
        print(f" Total eventos evaluados : {len(X_val)}")
        print(f" Eventos Normales     : {normales_count}")
        print(f" Anomalías Detectadas : {anomalias_count}")
        print("="*50 + "\n")

        total_val = len(X_val)
        anomaly_ratio = (anomalias_count / total_val) if total_val > 0 else 0.0
        normal_ratio = (normales_count / total_val) if total_val > 0 else 0.0
        mean_score = float(np.mean(puntuaciones)) if total_val > 0 else None

        metrics = {
            "model_name": "IsolationForest",
            "status": "trained",
            "precision": None,
            "recall": None,
            "f1_score": None,
            "contamination": contamination,
            "n_estimators": n_estimators,
            "trained_at": datetime.now(timezone.utc),
            "last_execution_at": datetime.now(timezone.utc),
            "training_rows": int(len(Xtrain)),
            "validation_rows": int(total_val),
            "detected_anomalies": int(anomalias_count),
            "detected_normals": int(normales_count),
            "anomaly_ratio": anomaly_ratio,
            "normal_ratio": normal_ratio,
            "mean_decision_score": mean_score,
            "message": "Último entrenamiento completado correctamente",
        }

        self.model = modelo
        try:
            with open(MODEL_PATH, "wb") as f:
                pickle.dump(modelo, f)
            logger.info("Modelo guardado en %s", MODEL_PATH)
        except Exception:
            logger.warning("No se pudo guardar el modelo en %s", MODEL_PATH)

        return modelo, metrics

    def predict(self, vector: list, model_name: str = "isolation_forest") -> tuple[float, bool]:
        """Retorna (anomaly_score, is_anomaly) para un vector preprocesado.
        El score de IsolationForest es negativo para anomalías y positivo para normales.
        model_name se ignora actualmente (hay un único modelo cargado), pero sirve
        como punto de extensión para cuando se soporte múltiples modelos simultáneos.
        """
        if self.model is None:
            return 0.0, False
        score = float(self.model.decision_function([vector])[0])
        is_anomaly = bool(self.model.predict([vector])[0] == -1)
        return score, is_anomaly

# Bloque de prueba independiente.
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    logger.info("Iniciando motor de pruebas...")
    dataset_crudo = []
    
    # Se usa una muestra pequena para probar el flujo completo.
    try:
        with open("../datasets/delinea_pam_synthetic_auditlogs_120k.jsonl", "r") as f:
            for i, line in enumerate(f):
                if i >= 1000:  
                    break
                dataset_crudo.append(json.loads(line.strip()))
        logger.info(f"Se han cargado {len(dataset_crudo)} logs.")
    except FileNotFoundError:
        logger.error("No se encontró el archivo 'delinea_pam_synthetic_auditlogs_120k.jsonl'.")
        exit()

    logger.info("Ajustando preprocesador y vectorizando...")
    preprocesador = DataPreprocessor()
    preprocesador.fit(dataset_crudo)
    vectores = [preprocesador.preprocess_log(log, is_training=False) for log in dataset_crudo]

    detector = MLDetector()
    modelo_entrenado = detector.train_model(vectores, dataset_crudo)
