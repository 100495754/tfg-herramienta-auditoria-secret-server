use std::env;

pub struct WorkerConfig {
    pub delinea_base_url: String,
    pub delinea_api_base_url: String,
    pub delinea_site_url: String,
    pub delinea_username: String,
    pub delinea_password: String,
    pub delinea_domain: String,
    pub delinea_disable_proxy: bool,
    pub delinea_accept_invalid_certs: bool,
    pub mongo_uri: String,
    pub mongo_db_name: String,
    pub worker_rpc_port: u16,
    pub sync_interval_hours: u64,
    /// Intervalo efectivo en segundos
    /// SYNC_INTERVAL_SECONDS (si existe) sobrescribe SYNC_INTERVAL_HOURS
    pub sync_interval_secs: u64,
}

impl WorkerConfig {
    /// Carga el fichero `.env` si existe y construye la config
    /// Panica con mensaje claro si falta alguna variable obligatoria
    pub fn load() -> Self {
        // Carga .env si existe; ignora el error si no hay fichero
        let _ = dotenvy::dotenv();
        let legacy_base_url = require("DELINEA_BASE_URL");

        let delinea_site_url =
            std::env::var("DELINEA_SITE_URL").unwrap_or_else(|_| legacy_base_url.clone());

        let delinea_api_base_url = std::env::var("DELINEA_API_BASE_URL")
            .unwrap_or_else(|_| format!("{}/api/v1", legacy_base_url.trim_end_matches('/')));

        let sync_interval_hours: u64 = optional_parsed("SYNC_INTERVAL_HOURS", 12);
        let sync_interval_secs: u64 = match env::var("SYNC_INTERVAL_SECONDS")
            .ok()
            .and_then(|v| v.parse().ok())
        {
            Some(secs) => {
                tracing::info!(
                    secs,
                    sync_interval_hours,
                    "SYNC_INTERVAL_SECONDS sobrescribe SYNC_INTERVAL_HOURS"
                );
                secs
            }
            None => sync_interval_hours * 3600,
        };

        Self {
            delinea_base_url: legacy_base_url,
            delinea_site_url,
            delinea_api_base_url,
            delinea_username: require("DELINEA_USERNAME"),
            delinea_password: require("DELINEA_PASSWORD"),
            delinea_domain: optional("DELINEA_DOMAIN", ""),
            delinea_disable_proxy: optional_bool("DELINEA_DISABLE_PROXY", false),
            delinea_accept_invalid_certs: optional_bool("DELINEA_ACCEPT_INVALID_CERTS", false),
            mongo_uri: require("MONGO_URI"),
            mongo_db_name: optional("MONGO_DB_NAME", "tfg_auditoria"),
            worker_rpc_port: optional_parsed("WORKER_RPC_PORT", 9200),
            sync_interval_hours,
            sync_interval_secs,
        }
    }

    /// Devuelve una version resumida de la config para logs de arranque
    pub fn summary(&self) -> String {
        format!(
            "delinea_base_url={} | delinea_username={} | mongo_uri={} | \
             mongo_db_name={} | worker_rpc_port={} | sync_interval={}s",
            self.delinea_base_url,
            self.delinea_username,
            self.mongo_uri,
            self.mongo_db_name,
            self.worker_rpc_port,
            self.sync_interval_secs,
        )
    }
}

// Helpers de configuracion

// Lee una variable obligatoria y falla con mensaje claro si no existe
fn require(key: &str) -> String {
    env::var(key).unwrap_or_else(|_| panic!("Variable de entorno obligatoria no encontrada: {key}"))
}

// Lee una variable opcional como texto
fn optional(key: &str, default: &str) -> String {
    env::var(key).unwrap_or_else(|_| default.to_owned())
}

// Lee una variable opcional y la convierte al tipo pedido
fn optional_parsed<T>(key: &str, default: T) -> T
where
    T: std::str::FromStr + Copy,
    T::Err: std::fmt::Debug,
{
    match env::var(key) {
        Ok(val) => val
            .parse::<T>()
            .unwrap_or_else(|e| panic!("Valor inválido para {key}='{val}': {e:?}")),
        Err(_) => default,
    }
}

// Lee booleanos de entorno sin romper si el valor no existe
fn optional_bool(key: &str, default: bool) -> bool {
    std::env::var(key)
        .ok()
        .and_then(|value| value.parse::<bool>().ok())
        .unwrap_or(default)
}
