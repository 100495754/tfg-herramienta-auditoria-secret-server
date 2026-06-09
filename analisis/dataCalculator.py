import logging
import time
from datetime import datetime, timedelta, timezone

from pymongo.database import Database

from config import (
    MONGO_COLLECTION_ALERTS,
    MONGO_COLLECTION_EVENTS,
    MONGO_COLLECTION_DASHBOARD_STATS,
    MONGO_COLLECTION_FREQUENCY_ACCESS,
    MONGO_COLLECTION_RULES,
    MONGO_COLLECTION_RULES_STATS,
)

logger = logging.getLogger(__name__)

_BUSINESS_HOUR_START = 8    # 08:00 UTC
_BUSINESS_HOUR_END   = 18   # 18:00 UTC 
_WINDOW_DAYS         = 7
_DEFAULT_INTERVAL_S  = 300  # 5 minutos


def _trend(current: float, previous: float) -> tuple[int, str]:
    """Devuelve (trend_percentage, trend_direction) comparando periodo actual vs anterior"""
    if previous == 0:
        pct = 100 if current > 0 else 0
    else:
        pct = round(abs((current - previous) / previous * 100))
    direction = "up" if current >= previous else "down"
    return pct, direction


def _fmt_ts(ts) -> str:
    """Formatea un timestamp (BSON Date o string ISO) a 'YYYY-MM-DD HH:MM'"""
    if isinstance(ts, datetime):
        return ts.strftime("%Y-%m-%d %H:%M")
    try:
        return datetime.fromisoformat(str(ts).replace("Z", "+00:00")).strftime("%Y-%m-%d %H:%M")
    except Exception:
        return str(ts)


class DataCalculator:
    def __init__(self, database: Database):
        """Recibe la base de datos usada para calcular widgets"""
        self.db = database

    # main_metrics
    def compute_main_metrics(self) -> dict:
        """
        Agrega los eventos de los ultimos 7 dias y del periodo anterior

        Calcula cuatro metricas principales:
        - accesos a secretos
        - anomalias detectadas
        - accesos fuera de horario
        - riesgo medio

        Cada valor se guarda junto a su tendencia en dashboard_stats
        """
        now            = datetime.now(timezone.utc)
        current_start  = now - timedelta(days=_WINDOW_DAYS)
        previous_start = now - timedelta(days=_WINDOW_DAYS * 2)

        pipeline = [
            # Se comparan 14 dias para obtener periodo actual y periodo anterior
            {
                "$match": {
                    "timestamp": {"$gte": previous_start, "$lt": now},
                }
            },
            # Unifica fechas BSON e ISO antes de agrupar
            {
                "$addFields": {
                    "_ts_date": {"$toDate": "$timestamp"},
                }
            },
            # Marca cada evento como current/previous y calcula hora y dia
            {
                "$addFields": {
                    "_period": {
                        "$cond": [
                            {"$gte": ["$_ts_date", current_start]},
                            "current",
                            "previous",
                        ]
                    },
                    "_hour": {"$hour": "$_ts_date"},
                    "_dow":  {"$dayOfWeek": "$_ts_date"},  # 1=Dom, 2=Lun … 7=Sáb
                }
            },
            {
                "$group": {
                    "_id": "$_period",
                    "total_secret_accesses": {
                        "$sum": {
                            "$cond": [
                                {
                                    "$regexMatch": {
                                        "input": {"$ifNull": ["$event.action", ""]},
                                        "regex": "^SECRET",
                                    }
                                },
                                1, 0,
                            ]
                        }
                    },
                    "anomalies_detected": {
                        "$sum": {
                            "$cond": [{"$eq": ["$analysis.is_anomaly", True]}, 1, 0]
                        }
                    },
                    "out_of_hours_accesses": {
                        "$sum": {
                            "$cond": [
                                {
                                    "$or": [
                                        {"$lt": ["$_hour", _BUSINESS_HOUR_START]},
                                        {"$gte": ["$_hour", _BUSINESS_HOUR_END]},
                                        {"$eq": ["$_dow", 1]},  # Domingo
                                        {"$eq": ["$_dow", 7]},  # Sábado
                                    ]
                                },
                                1, 0,
                            ]
                        }
                    },
                    "avg_risk": {"$avg": "$analysis.risk_score"},
                }
            },
        ]

        results = {
            doc["_id"]: doc
            for doc in self.db[MONGO_COLLECTION_EVENTS].aggregate(pipeline)
        }

        cur  = results.get("current",  {})
        prev = results.get("previous", {})

        # Mongo puede devolver None si no hay datos para una metrica
        def _val(d: dict, key: str, default=0):
            """Devuelve un valor numerico con fallback cuando Mongo trae None"""
            v = d.get(key)
            return default if v is None else v

        cur_tsa  = _val(cur,  "total_secret_accesses")
        cur_anom = _val(cur,  "anomalies_detected")
        cur_ooh  = _val(cur,  "out_of_hours_accesses")
        cur_risk = round(_val(cur,  "avg_risk", 0.0), 4)

        prev_tsa  = _val(prev, "total_secret_accesses")
        prev_anom = _val(prev, "anomalies_detected")
        prev_ooh  = _val(prev, "out_of_hours_accesses")
        prev_risk = round(_val(prev, "avg_risk", 0.0), 4)

        tsa_pct,  tsa_dir  = _trend(cur_tsa,  prev_tsa)
        anom_pct, anom_dir = _trend(cur_anom, prev_anom)
        ooh_pct,  ooh_dir  = _trend(cur_ooh,  prev_ooh)
        risk_pct, risk_dir = _trend(cur_risk, prev_risk)

        metrics = {
            "total_secret_accesses": {
                "value":            cur_tsa,
                "trend_percentage": tsa_pct,
                "trend_direction":  tsa_dir,
            },
            "anomalies_detected": {
                "value":            cur_anom,
                "trend_percentage": anom_pct,
                "trend_direction":  anom_dir,
            },
            "out_of_hours_accesses": {
                "value":            cur_ooh,
                "trend_percentage": ooh_pct,
                "trend_direction":  ooh_dir,
            },
            "average_risk_score": {
                "value":            cur_risk,
                "trend_percentage": risk_pct,
                "trend_direction":  risk_dir,
            },
        }

        self.db[MONGO_COLLECTION_DASHBOARD_STATS].update_one(
            {"widget_id": "main_metrics"},
            {"$set": {"metrics": metrics, "last_updated": datetime.now(timezone.utc)}},
            upsert=True,
        )

        logger.info(
            "main_metrics actualizado | secret=%d | anomalies=%d | ooh=%d | avg_risk=%.4f",
            cur_tsa, cur_anom, cur_ooh, cur_risk,
        )

        return metrics

    # risk_score_trend
    def compute_risk_score_trend(self) -> dict:
        """
        Calcula el riesgo medio diario de los ultimos 7 dias

        Los dias sin eventos se rellenan con 0 para que el frontend reciba
        siempre una serie completa
        """
        now   = datetime.now(timezone.utc)
        start = now - timedelta(days=_WINDOW_DAYS)

        pipeline = [
            {
                "$match": {
                    "timestamp": {"$gte": start, "$lt": now},
                }
            },
            {
                "$addFields": {
                    "_ts_date": {"$toDate": "$timestamp"},
                }
            },
            {
                "$group": {
                    "_id":      {"$dateToString": {"format": "%Y-%m-%d", "date": "$_ts_date"}},
                    "avg_risk": {"$avg": "$analysis.risk_score"},
                }
            },
        ]

        raw = {
            doc["_id"]: round(doc["avg_risk"] or 0.0, 4)
            for doc in self.db[MONGO_COLLECTION_EVENTS].aggregate(pipeline)
        }

        # Se reconstruye la serie completa en orden cronologico
        labels, data = [], []
        for offset in range(_WINDOW_DAYS - 1, -1, -1):
            day = (now - timedelta(days=offset)).date()
            labels.append(day.strftime("%d/%m"))
            data.append(raw.get(str(day), 0.0))

        self.db[MONGO_COLLECTION_DASHBOARD_STATS].update_one(
            {"widget_id": "risk_score_trend"},
            {"$set": {"data": data, "labels": labels, "last_updated": datetime.now(timezone.utc)}},
            upsert=True,
        )

        logger.info("risk_score_trend actualizado | dias=%d | valores=%s", _WINDOW_DAYS, data)
        return {"data": data, "labels": labels}

    # risk_per_category
    _CATEGORY_SWITCH = {
        "$switch": {
            "branches": [
                {
                    "case": {
                        "$regexMatch": {
                            "input": {"$ifNull": ["$event.action", ""]},
                            "regex": "^(USER|PASSWORD)",
                        }
                    },
                    "then": "Authentication",
                },
                {
                    "case": {
                        "$regexMatch": {
                            "input": {"$ifNull": ["$event.action", ""]},
                            "regex": "^SECRET",
                        }
                    },
                    "then": "Secret Access",
                },
                {
                    "case": {
                        "$regexMatch": {
                            "input": {"$ifNull": ["$event.action", ""]},
                            "regex": "^(POLICY|TEMPLATE)",
                        }
                    },
                    "then": "Privilege Escalation",
                },
                {
                    "case": {
                        "$regexMatch": {
                            "input": {"$ifNull": ["$event.action", ""]},
                            "regex": "^(SESSION|AUDIT)",
                        }
                    },
                    "then": "System Health",
                },
            ],
            "default": "Other",
        }
    }

    _CATEGORIES_ORDER = [
        "Authentication",
        "Secret Access",
        "Privilege Escalation",
        "System Health",
    ]

    def compute_risk_per_category(self) -> dict:
        """
        Agrupa las anomalias recientes por categoria funcional

        La categoria se infiere a partir de event.action para mantener una
        clasificacion estable aunque no venga informada en el log
        """
        now   = datetime.now(timezone.utc)
        start = now - timedelta(days=_WINDOW_DAYS)

        pipeline = [
            {
                "$match": {
                    "timestamp":           {"$gte": start, "$lt": now},
                    "analysis.is_anomaly": True,
                }
            },
            {
                "$addFields": {"_category": self._CATEGORY_SWITCH}
            },
            {
                "$group": {"_id": "$_category", "count": {"$sum": 1}}
            },
        ]

        raw = {
            doc["_id"]: doc["count"]
            for doc in self.db[MONGO_COLLECTION_EVENTS].aggregate(pipeline)
        }

        labels = self._CATEGORIES_ORDER
        data   = [raw.get(cat, 0) for cat in labels]

        self.db[MONGO_COLLECTION_DASHBOARD_STATS].update_one(
            {"widget_id": "risk_per_category"},
            {"$set": {"data": data, "labels": labels, "last_updated": datetime.now(timezone.utc)}},
            upsert=True,
        )

        logger.info("risk_per_category actualizado | %s", dict(zip(labels, data)))
        return {"data": data, "labels": labels}

    # recent_high_risk
    _RISK_LABEL_THRESHOLDS = [
        (0.9, "Critical"),
        (0.7, "High"),
        (0.4, "Medium"),
    ]

    @staticmethod
    def _risk_label(score: float) -> str:
        """Convierte un score numerico en etiqueta legible de riesgo"""
        for threshold, label in DataCalculator._RISK_LABEL_THRESHOLDS:
            if score >= threshold:
                return label
        return "Low"

    def compute_recent_high_risk(self, limit: int = 10) -> dict:
        """
        Recupera los ultimos eventos analizados y los adapta al formato del dashboard
        """
        cursor = (
            self.db[MONGO_COLLECTION_EVENTS]
            .find(
                {"analysis.risk_score": {"$exists": True}},
                {
                    "_id":                 0,
                    "timestamp":           1,
                    "actor.name":          1,
                    "event.action":        1,
                    "resource.name":       1,
                    "analysis.risk_score": 1,
                },
            )
            .sort("timestamp", -1)
            .limit(limit)
        )

        logs = []
        for doc in cursor:
            score = doc.get("analysis", {}).get("risk_score", 0.0) or 0.0
            logs.append({
                "time":     _fmt_ts(doc.get("timestamp", "")),
                "actor":    doc.get("actor",    {}).get("name",   ""),
                "action":   doc.get("event",    {}).get("action", ""),
                "resource": doc.get("resource", {}).get("name",   ""),
                "risk":     self._risk_label(score),
            })

        self.db[MONGO_COLLECTION_DASHBOARD_STATS].update_one(
            {"widget_id": "recent_high_risk"},
            {"$set": {"logs": logs, "last_updated": datetime.now(timezone.utc)}},
            upsert=True,
        )

        logger.info("recent_high_risk actualizado | entradas=%d", len(logs))
        return {"logs": logs}

    # rules_stats / summary_metrics
    _CRITICAL_THRESHOLD = 0.9

    def compute_rules_summary_metrics(self) -> dict:
        """
        Calcula el resumen de reglas: alertas recientes, reglas activas y riesgo critico
        """
        now            = datetime.now(timezone.utc)
        current_start  = now - timedelta(days=_WINDOW_DAYS)
        previous_start = now - timedelta(days=_WINDOW_DAYS * 2)

        alerts_col = self.db[MONGO_COLLECTION_ALERTS]
        rules_col  = self.db[MONGO_COLLECTION_RULES]

        cur_alerts  = alerts_col.count_documents({"created_at": {"$gte": current_start,  "$lt": now}})
        prev_alerts = alerts_col.count_documents({"created_at": {"$gte": previous_start, "$lt": current_start}})
        alerts_pct, alerts_dir = _trend(cur_alerts, prev_alerts)

        active_count = rules_col.count_documents({"is_active": True})
        total_count  = rules_col.count_documents({})

        critical_filter = {"analysis.risk_score": {"$gte": self._CRITICAL_THRESHOLD}}
        # Se usa el mismo filtro para periodo actual y anterior
        cur_crit  = alerts_col.count_documents({"created_at": {"$gte": current_start,  "$lt": now},            **critical_filter})
        prev_crit = alerts_col.count_documents({"created_at": {"$gte": previous_start, "$lt": current_start}, **critical_filter})
        crit_pct, crit_dir = _trend(cur_crit, prev_crit)

        metrics = {
            "alerts_triggered_7d": {
                "label":            "Alertas activadas (7d)",
                "value":            str(cur_alerts),
                "subtitle":         "Últimos 7 días",
                "trend_percentage": alerts_pct,
                "trend_direction":  alerts_dir,
            },
            "active_rules": {
                "label":            "Reglas activas",
                "value":            str(active_count),
                "subtitle":         f"De {total_count} configuradas",
                "trend_percentage": 0,
                "trend_direction":  "up",
            },
            "critical_risk_detected": {
                "label":            "Alertas de riesgo crítico",
                "value":            str(cur_crit),
                "subtitle":         f"risk_score >= {self._CRITICAL_THRESHOLD}",
                "trend_percentage": crit_pct,
                "trend_direction":  crit_dir,
            },
        }

        self.db[MONGO_COLLECTION_RULES_STATS].update_one(
            {"widget_id": "summary_metrics"},
            {"$set": {"metrics": metrics, "last_updated": datetime.now(timezone.utc)}},
            upsert=True,
        )

        logger.info(
            "summary_metrics actualizado | alerts_7d=%d | active_rules=%d/%d | critical=%d",
            cur_alerts, active_count, total_count, cur_crit,
        )

        return metrics

    # frequency_access / access_frequency
    _HOUR_LABELS = [f"{h:02d}" for h in range(24)]  # ["00", "01", ..., "23"]

    def compute_access_frequency(self) -> dict:
        """
        Cuenta accesos por hora UTC para el grafico de frecuencia

        Siempre devuelve 24 posiciones para simplificar el renderizado
        """
        now   = datetime.now(timezone.utc)
        start = now - timedelta(days=_WINDOW_DAYS)

        pipeline = [
            {
                "$match": {
                    "timestamp": {"$gte": start, "$lt": now},
                }
            },
            {
                "$addFields": {
                    "_ts_date": {"$toDate": "$timestamp"},
                }
            },
            {
                "$group": {
                    "_id":   {"$hour": "$_ts_date"},
                    "count": {"$sum": 1},
                }
            },
        ]

        raw = {
            doc["_id"]: doc["count"]
            for doc in self.db[MONGO_COLLECTION_EVENTS].aggregate(pipeline)
        }

        values = [raw.get(h, 0) for h in range(24)]

        self.db[MONGO_COLLECTION_FREQUENCY_ACCESS].update_one(
            {"widget_id": "access_frequency"},
            {
                "$set": {
                    "labels":       self._HOUR_LABELS,
                    "values":       values,
                    "last_updated": datetime.now(timezone.utc),
                }
            },
            upsert=True,
        )

        logger.info(
            "access_frequency actualizado | total_eventos=%d | hora_pico=%s",
            sum(values),
            f"{values.index(max(values)):02d}h" if any(values) else "N/A",
        )

        return {"labels": self._HOUR_LABELS, "values": values}

    # Bucle periodico
    def run_forever(self, interval_seconds: int = _DEFAULT_INTERVAL_S) -> None:
        """Recalcula periodicamente los datos derivados del dashboard"""
        logger.info("DataCalculator iniciado (intervalo: %ds).", interval_seconds)
        while True:
            try:
                self.compute_main_metrics()
            except Exception:
                logger.exception("Error calculando main_metrics")
            try:
                self.compute_risk_score_trend()
            except Exception:
                logger.exception("Error calculando risk_score_trend")
            try:
                self.compute_risk_per_category()
            except Exception:
                logger.exception("Error calculando risk_per_category")
            try:
                self.compute_recent_high_risk()
            except Exception:
                logger.exception("Error calculando recent_high_risk")
            try:
                self.compute_rules_summary_metrics()
            except Exception:
                logger.exception("Error calculando rules summary_metrics")
            try:
                self.compute_access_frequency()
            except Exception:
                logger.exception("Error calculando access_frequency")
            time.sleep(interval_seconds)
