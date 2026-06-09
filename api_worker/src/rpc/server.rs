use std::net::SocketAddr;
use std::sync::Arc;

use axum::{
    Router,
    routing::{get, post},
};
use tower_http::trace::TraceLayer;

use crate::orchestrator::WorkerOrchestrator;
use crate::rpc::handlers::{AppState, deep_dive, force_sync, health, sync_status};

/// Monta rutas RPC y deja Axum escuchando en el puerto configurado
pub async fn start(worker: WorkerOrchestrator) {
    let port = worker.rpc_port;
    let state = AppState {
        worker: Arc::new(worker),
    };

    // Endpoints internos consumidos por api-module y analisis
    let app = Router::new()
        .route("/health", get(health))
        .route("/sync/force", post(force_sync))
        .route("/sync/status", get(sync_status))
        .route("/deep-dive/:secret_id", get(deep_dive))
        .layer(TraceLayer::new_for_http())
        .with_state(state);

    let addr = SocketAddr::from(([0, 0, 0, 0], port));
    tracing::info!(%addr, "RPC Server escuchando");

    let listener = tokio::net::TcpListener::bind(addr)
        .await
        .unwrap_or_else(|e| panic!("No se pudo abrir puerto {port}: {e}"));

    axum::serve(listener, app)
        .await
        .unwrap_or_else(|e| tracing::error!(error = %e, "RPC Server error"));
}
