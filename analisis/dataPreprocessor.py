import math
import os
import pickle
import pandas as pd
from datetime import datetime, timezone
from sklearn.preprocessing import RobustScaler

# Constantes para detectar recursos sensibles
PRIVILEGED_TYPE_KW  = {"secret", "privileged", "domain", "admin", "root", "session"}
PRIVILEGED_NAME_KW  = {"domain admin", "administrator", "root", "breakglass",
                       "da-", "prod-admin", "vpn-breakglass", "sa-prod",
                       "win-admin", "linux-root"}

class DataPreprocessor:
    def __init__(self):
        """Inicializa mapas, scaler e historial usado por el vectorizador"""
        self.freq_maps   = {}
        self.total_events = 0
        self.scaler      = RobustScaler()
        self.user_history = {}
        self.is_fitted   = False

    # Modo entrenamiento: se calcula estado historico para usarlo en streaming
    def fit(self, historical_logs: list[dict]):
        """
        Entrena el preprocesador leyendo el historico completo

        Calcula mapas de frecuencia para variables categoricas, reconstruye
        las ventanas de actividad por usuario y ajusta el RobustScaler
        """
        if not historical_logs:
            return

        self.total_events = len(historical_logs)
        
        # Pandas facilita extraer campos anidados y contar frecuencias
        df = pd.json_normalize(historical_logs)

        # Algunos logs no traen todos los campos, asi que se normalizan defaults
        def get_col(col_name, default="unknown"):
            """Lee una columna de pandas o crea una serie con valor por defecto"""
            if col_name in df.columns:
                return df[col_name].fillna(default)
            return pd.Series([default] * len(df))

        # Extracción segura de columnas necesarias para calcular frecuencias
        # Rust envía actor.name; esquema legacy puede usar actor.user.name
        if "actor.name" in df.columns:
            actor_name = get_col("actor.name", "unknown_user")
        else:
            actor_name = get_col("actor.user.name", "unknown_user")
        actor_ip = get_col("actor.ip", "0.0.0.0")
        event_code = get_col("event.code", "unknown_code").astype(str)
        event_action = get_col("event.action", "unknown_action")
        event_category = get_col("event.category", "unknown_category")
        
        actor_subnet = actor_ip.apply(self._subnet24)

        # Frecuencias base para codificar categorias no numericas
        self.freq_maps = {
            "actor_name": actor_name.value_counts().to_dict(),
            "actor_ip": actor_ip.value_counts().to_dict(),
            "event_code": event_code.value_counts().to_dict(),
            "event_action": event_action.value_counts().to_dict(),
            "event_category": event_category.value_counts().to_dict(),
            "actor_subnet": actor_subnet.value_counts().to_dict(),
        }

        # El orden temporal importa para las ventanas por usuario
        sorted_logs = sorted(historical_logs, key=lambda x: self._parse_ts(x.get("timestamp", "")))
        self.user_history = {}
        raw_vectors = []

        for log in sorted_logs:
            raw_vectors.append(self.preprocess_log(log, is_training=True))

        self.scaler.fit(raw_vectors)
        self.is_fitted = True

    # Modo inferencia: convierte cada evento entrante en el vector esperado por ML
    def preprocess_log(self, log: dict, is_training: bool = False) -> list[float]:
        """
        Convierte un unico evento JSON en un vector numerico de 22 dimensiones

        Usa atributos nativos, codificacion por frecuencia, senales temporales
        y ventanas de actividad recientes del usuario
        """
        # Se aceptan variantes del esquema para mantener compatibilidad
        ts = self._parse_ts(log.get("timestamp", datetime.now(timezone.utc).isoformat()))
        actor = (log.get("actor", {}).get("user", {}) or {}).get("name") \
                or log.get("actor", {}).get("name", "unknown_user")
        ip = log.get("actor", {}).get("ip", "0.0.0.0")
        
        severity = float(log.get("event", {}).get("severity", 0))
        code = str(log.get("event",  {}).get("code", "unknown_code"))
        action = log.get("event",    {}).get("action", "unknown_action")
        category = log.get("event",  {}).get("category", "unknown_category")
        res_type = (log.get("resource", {}).get("type")
                    or log.get("resource", {}).get("resource_type")
                    or "unknown_resource_type")
        res_name = log.get("resource", {}).get("name", "unknown_resource")
        
        # La subred reduce cardinalidad sin perder contexto de origen
        subnet = self._subnet24(ip)

        # El retraso de ingesta puede revelar lotes o problemas de envio
        ingested_str = log.get("ingested_at", log.get("timestamp"))
        ingested_ts = self._parse_ts(ingested_str) if ingested_str else ts
        lag_s = max((ingested_ts - ts).total_seconds(), 0.0)

        lf = self._laplace_freq
        fm = self.freq_maps
        h, d = ts.hour, ts.weekday()

        if actor not in self.user_history:
            self.user_history[actor] = []

        # Solo se conservan eventos recientes para no crecer sin limite
        history = self._prune_history(actor, ts)

        # Ventanas cortas, medias y largas capturan ritmos distintos
        v5,  s5,  e5  = self._window(history, ts, 5)
        v30, s30, e30 = self._window(history, ts, 30)
        v60, s60, e60 = self._window(history, ts, 60)

        # El orden del vector debe coincidir con el usado en entrenamiento
        vector = [
            # FASE 1: Nativas directas
            severity,
            lf(code, fm.get("event_code", {})),
            self._is_privileged(res_type, res_name),
            
            # FASE 2: Codificación Categórica (Frequency Encoding + Laplace Smoothing)
            lf(actor,    fm.get("actor_name",     {})),
            lf(ip,       fm.get("actor_ip",       {})),
            lf(action,   fm.get("event_action",   {})),
            lf(category, fm.get("event_category", {})),
            
            # FASE 3: Enriquecimiento de red codificado
            lf(subnet,   fm.get("actor_subnet",   {})),
            
            # FASE 4: Transformación Cíclica Temporal (Seno y Coseno)
            math.sin(2 * math.pi * h / 24),
            math.cos(2 * math.pi * h / 24),
            math.sin(2 * math.pi * d / 7),
            math.cos(2 * math.pi * d / 7),
            math.log1p(lag_s), # Logaritmo del lag para suavizar picos extremos
            
            # FASE 5: Ventanas Deslizantes (5, 30 y 60 minutos)
            v5,  s5,  e5,
            v30, s30, e30,
            v60, s60, e60,
        ]

        # FASE 6: RobustScaler
        # Solo se aplica en producción (cuando no estamos entrenando) para evitar el Data Leakage
        if not is_training and self.is_fitted:
            vector = self.scaler.transform([vector])[0].tolist()

        # Este estado alimenta las ventanas de los siguientes eventos del usuario
        self.user_history[actor].append({
            "ts": ts,
            "resource_name": res_name,
            "is_auth_attempt": "LOGIN" in action.upper() or category == "authentication",
            "is_auth_failure": "LOGIN" in action.upper() and "FAILED" in action.upper(),
        })

        return vector

    # Persistencia del estado aprendido
    def save_state(self, path: str) -> None:
        """Guarda en disco frecuencias, scaler y estado de ajuste"""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        state = {
            "freq_maps": self.freq_maps,
            "total_events": self.total_events,
            "is_fitted": self.is_fitted,
            "scaler": self.scaler,
        }
        with open(path, "wb") as f:
            pickle.dump(state, f)

    def load_state(self, path: str) -> bool:
        """Carga el estado aprendido si existe en disco"""
        if not os.path.exists(path):
            return False
        with open(path, "rb") as f:
            state = pickle.load(f)
        self.freq_maps    = state["freq_maps"]
        self.total_events = state["total_events"]
        self.is_fitted    = state["is_fitted"]
        self.scaler       = state["scaler"]
        return True

    # Helpers de transformacion
    @staticmethod
    def _parse_ts(ts_str) -> datetime:
        """Convierte ISO-8601 o BSON extended JSON a datetime en UTC.
        Rust serializa bson::DateTime como {"$date": {"$numberLong": "<ms>"}}
        """
        if isinstance(ts_str, dict):
            date_val = ts_str.get("$date", ts_str)
            ms = int(date_val.get("$numberLong", 0)) if isinstance(date_val, dict) else int(date_val)
            return datetime.fromtimestamp(ms / 1000, tz=timezone.utc)
        return datetime.fromisoformat(ts_str.replace("Z", "+00:00")).astimezone(timezone.utc)

    @staticmethod
    def _subnet24(ip: str) -> str:
        """Devuelve la subred /24 de una IP"""
        parts = ip.split(".")
        return f"{parts[0]}.{parts[1]}.{parts[2]}.0/24" if len(parts) == 4 else "unknown/24"

    def _laplace_freq(self, value: str, count_map: dict) -> float:
        """
        Suaviza la frecuencia para categorias poco vistas

        Evita que una categoria nueva o rara tenga probabilidad cero
        """
        total   = max(self.total_events, 1)
        uniques = max(len(count_map), 1)
        return (count_map.get(value, 0) + 1) / (total + uniques)

    @staticmethod
    def _is_privileged(res_type: str, res_name: str) -> float:
        """Marca recursos que parecen privilegiados"""
        t, n = res_type.lower(), res_name.lower()
        return 1.0 if (any(k in t for k in PRIVILEGED_TYPE_KW)
                       or any(k in n for k in PRIVILEGED_NAME_KW)) else 0.0

    def _prune_history(self, actor: str, ts: datetime) -> list:
        """Conserva solo el historial reciente del usuario"""
        history = [e for e in self.user_history.get(actor, [])
                   if 0 <= (ts - e["ts"]).total_seconds() <= 3600]
        self.user_history[actor] = history
        return history

    @staticmethod
    def _window(history: list, ts: datetime, minutes: int) -> tuple[float, float, float]:
        """
        Calcula actividad, secretos unicos y errores en una ventana temporal
        """
        limit  = minutes * 60
        events = [e for e in history if (ts - e["ts"]).total_seconds() <= limit]
        
        n_att  = sum(1 for e in events if e["is_auth_attempt"])
        n_fail = sum(1 for e in events if e["is_auth_failure"])
        
        velocity = float(len(events))
        unique_secrets = float(len({e["resource_name"] for e in events if e["resource_name"]}))
        error_ratio = (n_fail / n_att) if n_att > 0 else 0.0
        
        return velocity, unique_secrets, error_ratio
