use api_worker::config::WorkerConfig;
use api_worker::orchestrator::WorkerOrchestrator;

#[tokio::main]
async fn main() {
    // LOG_FORMAT y RUST_LOG deben estar disponibles antes de iniciar tracing
    let _ = dotenvy::dotenv();

    init_tracing();

    let cfg = WorkerConfig::load();
    tracing::info!(config = %cfg.summary(), "Config cargada");

    WorkerOrchestrator::run(&cfg).await;
}

// Configura logs en texto o JSON segun el entorno
fn init_tracing() {
    use tracing_subscriber::{EnvFilter, fmt};

    let filter = EnvFilter::try_from_default_env().unwrap_or_else(|_| EnvFilter::new("info"));

    if std::env::var("LOG_FORMAT").as_deref() == Ok("json") {
        fmt().json().with_env_filter(filter).init();
    } else {
        fmt().with_env_filter(filter).init();
    }
}
