"""
CLASE DESTINADA A DETECTOR DE REGLAS BÁSICAS
"""
import operator
from datetime import datetime

_ENTITY_TYPES = ("IP", "USER", "SECRET_NAME")

class RuleBasedDetector:
    def __init__(self, initial_config=None):
        """Prepara reglas, listas de exclusion y operadores soportados"""
        self.config = initial_config if initial_config is not None else {}

        # Listas cargadas desde MongoDB y separadas por tipo de entidad
        self.whitelist: dict[str, set] = {t: set() for t in _ENTITY_TYPES}
        self.blacklist: dict[str, set] = {t: set() for t in _ENTITY_TYPES}

        self.dynamic_rules: list = []

        self.ops = {
            "==": operator.eq,
            "!=": operator.ne,
            ">": operator.gt,
            "<": operator.lt,
            ">=": operator.ge,
            "<=": operator.le,
            "in": lambda a, b: a in b,
            "not_in": lambda a, b: a not in b,
            # Operador usado por reglas con listas de palabras clave
            "contains_any": lambda log_str, keywords: any(
                k.lower() in str(log_str).lower() for k in keywords
            ),
        }

    # Carga de configuracion
    def load_rules(self, new_config: dict):
        """Sobrescribe la configuración de horario/empresa"""
        self.config = new_config

    def load_dynamic_rules(self, rules: list):
        """Sobrescribe la lista de reglas dinámicas"""
        self.dynamic_rules = rules

    def load_whitelist(self, whitelist_by_type: dict):
        """
        Acepta un dict con claves IP / USER / SECRET_NAME cuyo valor
        es una lista de strings. Cualquier tipo no presente se vacía
        """
        for t in _ENTITY_TYPES:
            self.whitelist[t] = set(whitelist_by_type.get(t, []))

    def load_blacklist(self, blacklist_by_type: dict):
        """Mismo contrato que load_whitelist pero para la blacklist"""
        for t in _ENTITY_TYPES:
            self.blacklist[t] = set(blacklist_by_type.get(t, []))

    # Checks individuales
    def _get_nested_field(self, log: dict, field_path: str):
        """Acceso a campos anidados por notación de punto, como actor.ip"""
        keys = field_path.split(".")
        value = log
        try:
            for key in keys:
                value = value[key]
            return value
        except (KeyError, TypeError):
            return None

    def _match_list(self, store: dict[str, set], log: dict) -> bool:
        """Comprueba si IP, usuario o secreto aparecen en una lista cargada"""
        ip = self._get_nested_field(log, "actor.ip")
        user = self._get_nested_field(log, "actor.name")
        secret = self._get_nested_field(log, "resource.name")
        return (
            (ip and ip in store["IP"])
            or (user and user in store["USER"])
            or (secret and secret in store["SECRET_NAME"])
        )

    def check_whitelist(self, log: dict) -> bool:
        """Indica si el evento debe quedar excluido por whitelist"""
        return bool(any(self.whitelist[t] for t in _ENTITY_TYPES)) and self._match_list(self.whitelist, log)

    def check_blacklist(self, log: dict) -> bool:
        """Indica si el evento coincide con una entidad de alto riesgo"""
        return bool(any(self.blacklist[t] for t in _ENTITY_TYPES)) and self._match_list(self.blacklist, log)

    def check_business_hours(self, log: dict) -> int:
        """Evalua si el evento ocurre fuera del horario configurado"""
        try:
            timestamp_str = log.get("timestamp", "").replace("Z", "+00:00")
            dt = datetime.fromisoformat(timestamp_str)

            hora_actual = dt.time()
            dia_semana = dt.weekday()  # 0 = Lunes, 6 = Domingo

            if dia_semana > 4:
                return 1

            # Horario global de la empresa
            start_time = datetime.strptime(
                self.config.get("hora_start", "08:00"), "%H:%M"
            ).time()
            end_time = datetime.strptime(
                self.config.get("hora_end", "18:00"), "%H:%M"
            ).time()

            return 0 if start_time <= hora_actual <= end_time else 1

        except (ValueError, TypeError, AttributeError):
            return -1

    def evaluate_generic_rule(self, log: dict, rule: dict) -> int:
        """Devuelve: 1 (match/riesgo), 0 (no match), -1 (error)"""
        log_value = self._get_nested_field(log, rule["field_to_check"])
        if log_value is None:
            return -1

        compare_function = self.ops.get(rule["operator"])
        if not compare_function:
            return -1

        try:
            return 1 if compare_function(log_value, rule["target_value"]) else 0
        except TypeError:
            return -1

    def detect(self, log: dict) -> float:
        """Combina listas, horario y reglas dinamicas en un score 0..1"""
        # Blacklist y whitelist tienen prioridad sobre el resto de reglas
        if self.check_blacklist(log):
            print("Alerta: entidad en BLACKLIST detectada.")
            return 1.0

        if self.check_whitelist(log):
            return 0.0

        risk_score = 0.0

        # Accesos fuera del horario laboral suben el riesgo base
        status_horario = self.check_business_hours(log)
        if status_horario == 1:
            risk_score += 0.5
        elif status_horario == -1:
            print("Aviso: timestamp del log con formato inesperado.")

        # Reglas dinamicas definidas desde la configuracion
        for rule in self.dynamic_rules:
            if not rule.get("is_active", True):
                continue

            status = self.evaluate_generic_rule(log, rule)
            if status == 1:
                risk_score += rule["risk_score"]
                print(f"Alerta: ha saltado la regla '{rule['name']}'")
            elif status == -1:
                print(f"Error evaluando la regla '{rule['name']}' contra este log.")

        return min(1.0, risk_score)
