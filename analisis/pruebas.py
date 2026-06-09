"""from pymongo import MongoClient
from datetime import datetime, timezone, timedelta

def poblar_whitelist():
    # 1. Conexión a la base de datos
    uri = "mongodb://192.168.112.113:27017"
    client = MongoClient(uri)
    
    try:
        database = client.get_database("security_logs")
        exclusions = database.get_collection("exclusions")
        
        # Tiempos de referencia
        ahora = datetime.now(timezone.utc)
        en_un_ano = ahora + timedelta(days=365)
        en_un_mes = ahora + timedelta(days=30)

        # 2. Creamos los documentos de prueba
        documentos = [
            {
                "entity_type": "IP",              
                "entity_value": "192.168.100.45", 
                "reason": "Servidor automatizado de copias de seguridad nocturnas",
                "is_active": True,
                "created_by": "admin_auditoria",
                "created_at": ahora,
                "expires_at": en_un_ano  # Expira en 2027
            },
            {
                "entity_type": "user",              
                "entity_value": "ThycoticSystem", 
                "reason": "Cuenta de servicio del orquestador interno",
                "is_active": True,
                "created_by": "admin_auditoria",
                "created_at": ahora,
                "expires_at": en_un_mes  # Expira en 30 días
            }
        ]

        # 3. Insertamos los documentos
        # Usamos insert_many porque vamos a meter una lista de diccionarios de golpe
        resultado = exclusions.insert_many(documentos)
        
        print(f"¡Éxito! Se han insertado {len(resultado.inserted_ids)} documentos en 'exclusions'.")
        print(f"IDs generados: {resultado.inserted_ids}")

    except Exception as e:
        print(f"Error al insertar los datos: {e}")
    finally:
        client.close()

# Ejecutamos la función
if __name__ == "__main__":
    poblar_whitelist()"""

"""import json
import logging
import sys
from dataPreprocessor import DataPreprocessor

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

def test_jsonl_dataset(file_path):
    logs = []
    
    # 1. Leer las primeras 1000 líneas del JSONL
    try:
        with open(file_path, 'r') as f:
            for i, line in enumerate(f):
                if i >= 1000: break
                logs.append(json.loads(line.strip()))
        logging.info(f"Cargados {len(logs)} logs de prueba exitosamente.")
    except Exception as e:
        logging.error(f"Error leyendo el archivo JSONL: {e}")
        return

    # 2. Probar el preprocesador
    try:
        preprocessor = DataPreprocessor()
        logging.info("Ejecutando fit() con Pandas...")
        preprocessor.fit(logs)
        logging.info("fit() completado. RobustScaler entrenado.")

        logging.info("Ejecutando transform() en el primer log...")
        vector = preprocessor.preprocess_log(logs[0], is_training=False)
        
        logging.info(f"¡ÉXITO! Vector generado con {len(vector)} dimensiones.")
        logging.info(f"Muestra del vector: {vector[:5]}")
        
    except Exception as e:
        logging.error(f"El preprocesador falló con tus datos. Error: {e}")

if __name__ == "__main__":
    test_jsonl_dataset("../datasets/delinea_pam_synthetic_auditlogs_120k.jsonl")"""

import numpy as np
from sklearn.ensemble import IsolationForest

# 1. CREAMOS LOS DATOS (Un plano 2D muy sencillo)
# 5 usuarios normales agrupados cerca del centro (valores bajos)
usuarios_normales = [
    [1.0, 1.1],
    [1.2, 0.9],
    [0.9, 1.0],
    [1.1, 1.2],
    [1.0, 1.0]
]

# 1 atacante con un comportamiento extremo (valores muy altos)
hacker = [
    [8.0, 9.5]
]

# Juntamos todos los datos para entrenar al modelo
X_entrenamiento = usuarios_normales + hacker

# 2. INICIALIZAMOS EL MODELO
# contamination=0.15 significa que le decimos: "Calculo que el 15% de mis datos son anomalías"
# (Como tenemos 6 puntos en total, el 15% es aproximadamente 1 punto).
modelo = IsolationForest(contamination=0.15, random_state=42)

# 3. ENTRENAMOS EL MODELO (Fase Offline)
# Aquí el algoritmo traza líneas aleatorias. 
# El hacker se aislará rapidísimo (ruta corta). Los normales tardarán más (ruta larga).
print("Entrenando el modelo...")
modelo.fit(X_entrenamiento)

# 4. PROBAMOS EL MODELO CON DATOS NUEVOS (Fase Online)
# Llegan dos eventos en tiempo real: uno normal y un ataque brutal.
nuevos_eventos = [
    [1.05, 1.05], # Evento A: Muy parecido a los normales
    [2.0, 2.0], 
    [15.0, 20.0]  # Evento B: Una locura total, peor que el hacker original
]

print("\n--- RESULTADOS DE LA PREDICCIÓN ---")

# predict() devuelve 1 (Normal) o -1 (Anomalía)
predicciones = modelo.predict(nuevos_eventos)

# decision_function() devuelve la puntuación pura (negativo = anomalía)
puntuaciones = modelo.decision_function(nuevos_eventos)

for i, evento in enumerate(nuevos_eventos):
    es_anomalia = "SÍ (Anomalía)" if predicciones[i] == -1 else "NO (Normal)"
    score = puntuaciones[i]
    
    print(f"Evento {evento}:")
    print(f"  -> ¿Es Anomalía?: {es_anomalia}")
    print(f"  -> Puntuación (Score): {score:.4f}\n")