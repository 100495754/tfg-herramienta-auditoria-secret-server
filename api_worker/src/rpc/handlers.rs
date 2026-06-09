use std::sync::Arc;
use std::sync::atomic::Ordering;

use axum::{
    Json,
    extract::{Path, State},
    http::StatusCode,
    response::{IntoResponse, Response},
};
use serde::Serialize;
use serde_json::json;

use crate::delinea::models::secret_metadata_from_value;
use crate::orchestrator::{SyncReport, WorkerOrchestrator, run_sync_cycle};

#[derive(Clone)]
pub struct AppState {
    pub worker: Arc<WorkerOrchestrator>,
}

#[derive(Serialize)]
pub struct HealthResponse {
    worker: &'static str,
    delinea: bool,
    mongo: bool,
    last_sync: Option<SyncReportResponse>,
}

/// Devuelve el estado basico del worker, Delinea y Mongo
pub async fn health(State(state): State<AppState>) -> Json<HealthResponse> {
    let delinea = state.worker.client.healthcheck().await.is_ok();
    let mongo = state.worker.cache.ping().await;
    let last_sync = state
        .worker
        .last_report
        .read()
        .await
        .as_ref()
        .map(SyncReportResponse::from);

    Json(HealthResponse {
        worker: "ok",
        delinea,
        mongo,
        last_sync,
    })
}

/// Lanza una sincronizacion bajo demanda si no hay otra en curso
pub async fn force_sync(State(state): State<AppState>) -> Response {
    // La bandera evita que dos sincronizaciones escriban cache a la vez
    if state
        .worker
        .sync_in_progress
        .compare_exchange(false, true, Ordering::Acquire, Ordering::Relaxed)
        .is_err()
    {
        return (
            StatusCode::CONFLICT,
            Json(json!({ "status": "conflict", "message": "Sync ya en progreso" })),
        )
            .into_response();
    }

    // El ciclo corre en segundo plano para responder rapido al cliente HTTP
    let api = Arc::clone(&state.worker.api);
    let cache = Arc::clone(&state.worker.cache);
    let last_report = Arc::clone(&state.worker.last_report);
    let flag = Arc::clone(&state.worker.sync_in_progress);

    tokio::spawn(async move {
        let report = run_sync_cycle(&api, &cache).await;
        if report.success {
            tracing::info!(
                duration_ms = report.duration_ms,
                folders_count = report.folders_count,
                users_count = report.users_count,
                templates_count = report.templates_count,
                "Sync forzado completado"
            );
        } else {
            tracing::error!(
                duration_ms = report.duration_ms,
                folders_count = report.folders_count,
                users_count = report.users_count,
                templates_count = report.templates_count,
                "Sync forzado FALLIDO"
            );
            cache
                .insert_system_event(
                    "error",
                    "Sync forzado con Delinea fallido",
                    Some(serde_json::json!({
                        "duration_ms":     report.duration_ms,
                        "folders_count":   report.folders_count,
                        "users_count":     report.users_count,
                        "templates_count": report.templates_count,
                    })),
                )
                .await;
        }
        *last_report.write().await = Some(report);
        flag.store(false, Ordering::Release);
    });

    (
        StatusCode::ACCEPTED,
        Json(json!({ "status": "accepted", "message": "Sync iniciado" })),
    )
        .into_response()
}

/// Consulta el ultimo informe de sincronizacion disponible
pub async fn sync_status(State(state): State<AppState>) -> Response {
    let guard = state.worker.last_report.read().await;
    match &*guard {
        None => StatusCode::NOT_FOUND.into_response(),
        Some(r) => Json(SyncReportResponse::from(r)).into_response(),
    }
}

/// Recupera metadata de un secreto y guarda contexto adicional en cache
pub async fn deep_dive(
    State(state): State<AppState>,
    Path(secret_id): Path<i64>,
) -> impl IntoResponse {
    match state.worker.api.get_secret_by_id(secret_id).await {
        Ok(secret_json) => match secret_metadata_from_value(&secret_json) {
            Some(metadata) => {
                // Se cachea la metadata completa antes de calcular contexto adicional
                if let Err(e) = state
                    .worker
                    .cache
                    .upsert_secret_metadata(metadata.clone())
                    .await
                {
                    tracing::error!(error = %e, "Error cacheando secret metadata");
                }

                let folder_secrets_count = if let Some(folder_id) = metadata.folder_id {
                    // El analizador usa este dato como contexto de criticidad del secreto
                    match state.worker.api.get_secrets_by_folder(folder_id).await {
                        Ok(secrets) => {
                            let count = secrets.len();
                            for secret in secrets {
                                if let Err(e) =
                                    state.worker.cache.upsert_secret_summary(secret).await
                                {
                                    tracing::warn!(
                                        error = %e,
                                        folder_id,
                                        "Error cacheando secret summary"
                                    );
                                }
                            }
                            count
                        }
                        Err(e) => {
                            tracing::warn!(
                                error = %e,
                                folder_id,
                                "No se pudo obtener secretos del folder; continuando sin ellos"
                            );
                            0
                        }
                    }
                } else {
                    0
                };

                let mut response = serde_json::to_value(&metadata).unwrap_or(serde_json::json!({}));
                response["folder_secrets_count"] = serde_json::json!(folder_secrets_count);
                Json(response).into_response()
            }
            None => (
                StatusCode::BAD_GATEWAY,
                Json(json!({
                    "error": "Respuesta de Secret Server no contiene metadata mínima"
                })),
            )
                .into_response(),
        },
        Err(e) => {
            tracing::error!(error = %e, secret_id, "Error en deep-dive");
            (
                StatusCode::BAD_GATEWAY,
                Json(json!({
                    "error": "No se pudo obtener el secreto desde Secret Server"
                })),
            )
                .into_response()
        }
    }
}

#[derive(Serialize)]
pub struct SyncReportResponse {
    pub success: bool,
    pub duration_ms: u64,
    pub folders_count: usize,
    pub folder_permissions_count: usize,
    pub users_count: usize,
    pub groups_count: usize,
    pub group_roles_count: usize,
    pub templates_count: usize,
}

impl From<&SyncReport> for SyncReportResponse {
    /// Adapta el informe interno al formato JSON de la API RPC
    fn from(r: &SyncReport) -> Self {
        Self {
            success: r.success,
            duration_ms: r.duration_ms,
            folders_count: r.folders_count,
            folder_permissions_count: r.folder_permissions_count,
            users_count: r.users_count,
            groups_count: r.groups_count,
            group_roles_count: r.group_roles_count,
            templates_count: r.templates_count,
        }
    }
}
