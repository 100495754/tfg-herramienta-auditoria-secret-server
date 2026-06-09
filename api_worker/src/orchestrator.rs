use serde::Serialize;
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::time::Duration;
use std::time::Instant;

use tokio::sync::RwLock;
use tokio::time::MissedTickBehavior;

use crate::cache::manager::CacheManager;
use crate::config::WorkerConfig;
use crate::delinea::api_calls::SSApiCalls;
use crate::delinea::client::DelineaClient;

// Resumen del ultimo ciclo de sincronizacion
#[derive(Debug, Clone, Serialize)]
pub struct SyncReport {
    pub duration_ms: u64,
    pub folders_count: usize,
    pub folder_permissions_count: usize,
    pub users_count: usize,
    pub groups_count: usize,
    pub group_roles_count: usize,
    pub templates_count: usize,
    pub success: bool,
}

// Sincroniza Delinea con Mongo sin depender del estado del orquestador
/// Ejecuta un ciclo completo de sincronizacion y devuelve un resumen
pub async fn run_sync_cycle(api: &SSApiCalls, cache: &CacheManager) -> SyncReport {
    let start = Instant::now();

    let mut success = true;
    let mut folders_count = 0usize;
    let mut folder_permissions_count = 0usize;
    let mut users_count = 0usize;
    let mut groups_count = 0usize;
    let mut group_roles_count = 0usize;
    let mut templates_count = 0usize;

    // Carpetas y permisos se sincronizan juntas porque los permisos dependen del arbol
    match api.get_folders().await {
        Ok(folders) => {
            folders_count = folders.len();

            if let Err(e) = cache.upsert_folders(folders.clone()).await {
                tracing::error!(error = %e, "Error cacheando folders");
                success = false;
            }

            match api.get_all_folder_permissions(&folders).await {
                Ok(permissions) => {
                    folder_permissions_count = permissions.len();

                    if let Err(e) = cache.upsert_folder_permissions(permissions).await {
                        tracing::error!(error = %e, "Error cacheando folder permissions");
                        success = false;
                    }
                }
                Err(e) => {
                    tracing::error!(
                        error = %e,
                        "Error obteniendo folder permissions de Delinea"
                    );
                    success = false;
                }
            }
        }
        Err(e) => {
            tracing::error!(error = %e, "Error obteniendo folders de Delinea");
            success = false;
        }
    }

    // El resto de entidades se cachean aunque una parte anterior falle
    match api.get_users().await {
        Ok(users) => {
            users_count = users.len();

            if let Err(e) = cache.upsert_users(users).await {
                tracing::error!(error = %e, "Error cacheando users");
                success = false;
            }
        }
        Err(e) => {
            tracing::error!(error = %e, "Error obteniendo users de Delinea");
            success = false;
        }
    }

    match api.get_groups().await {
        Ok(groups) => {
            groups_count = groups.len();

            if let Err(e) = cache.upsert_groups(groups.clone()).await {
                tracing::error!(error = %e, "Error cacheando groups");
                success = false;
            }

            match api.get_all_group_roles(&groups).await {
                Ok(group_roles) => {
                    group_roles_count = group_roles.len();

                    if let Err(e) = cache.upsert_group_roles(group_roles).await {
                        tracing::error!(error = %e, "Error cacheando group roles");
                        success = false;
                    }
                }
                Err(e) => {
                    tracing::error!(
                        error = %e,
                        "Error obteniendo group roles de Delinea"
                    );
                    success = false;
                }
            }
        }
        Err(e) => {
            tracing::error!(error = %e, "Error obteniendo groups de Delinea");
            success = false;
        }
    }

    match api.get_templates().await {
        Ok(templates) => {
            templates_count = templates.len();

            if let Err(e) = cache.upsert_templates(templates).await {
                tracing::error!(error = %e, "Error cacheando templates");
                success = false;
            }
        }
        Err(e) => {
            tracing::error!(error = %e, "Error obteniendo templates de Delinea");
            success = false;
        }
    }

    SyncReport {
        duration_ms: start.elapsed().as_millis() as u64,
        folders_count,
        folder_permissions_count,
        users_count,
        groups_count,
        group_roles_count,
        templates_count,
        success,
    }
}

// Mantiene vivos el ciclo de sync y el servidor RPC
#[derive(Clone)]
pub struct WorkerOrchestrator {
    pub client: Arc<DelineaClient>,
    pub cache: Arc<CacheManager>,
    pub api: Arc<SSApiCalls>,
    pub last_report: Arc<RwLock<Option<SyncReport>>>,
    pub sync_in_progress: Arc<AtomicBool>,
    sync_interval: Duration,
    pub rpc_port: u16,
}

impl WorkerOrchestrator {
    /// Construye cliente, cache y API antes de arrancar tareas
    async fn build(config: &WorkerConfig) -> Result<Self, String> {
        let client = Arc::new(DelineaClient::new(config));
        let cache = Arc::new(
            CacheManager::new(&config.mongo_uri, &config.mongo_db_name)
                .await
                .map_err(|e| format!("Error conectando a MongoDB: {e}"))?,
        );
        let api = Arc::new(SSApiCalls::new(Arc::clone(&client)));

        Ok(Self {
            client,
            cache,
            api,
            last_report: Arc::new(RwLock::new(None)),
            sync_in_progress: Arc::new(AtomicBool::new(false)),
            sync_interval: Duration::from_secs(config.sync_interval_secs),
            rpc_port: config.worker_rpc_port,
        })
    }

    /// Arranca el worker completo y espera sus tareas principales
    pub async fn run(config: &WorkerConfig) {
        tracing::info!("API Worker iniciado");

        let worker = match Self::build(config).await {
            Ok(w) => w,
            Err(e) => {
                tracing::error!(error = %e, "Fallo crítico al inicializar el worker");
                return;
            }
        };

        match worker.client.healthcheck().await {
            Ok(_) => tracing::info!("Healthcheck de Delinea OK"),
            Err(e) => tracing::warn!(error = %e, "Healthcheck de Delinea fallido"),
        }

        match worker.client.authenticate().await {
            Ok(()) => tracing::info!("Autenticación con Delinea completada"),
            Err(e) => {
                tracing::error!(error = %e, "Fallo crítico de autenticación con Delinea");
                worker
                    .cache
                    .insert_system_event(
                        "error",
                        "Fallo de autenticación con Delinea",
                        Some(serde_json::json!({ "error": e.to_string() })),
                    )
                    .await;
                return;
            }
        }

        // Tarea 1: sincronizacion periodica
        let sync_worker = worker.clone();
        let sync_handle = tokio::spawn(async move {
            sync_worker.run_background_sync().await;
        });

        // Tarea 2: API interna para health, sync y deep-dive
        let rpc_worker = worker.clone();
        let rpc_handle = tokio::spawn(async move {
            crate::rpc::server::start(rpc_worker).await;
        });

        tokio::select! {
            res = sync_handle => tracing::error!(?res, "Background Sync terminó inesperadamente"),
            res = rpc_handle  => tracing::error!(?res, "RPC Server terminó inesperadamente"),
        }
    }

    // Bucle de sincronizacion proactiva
    async fn run_background_sync(&self) {
        let mut interval = tokio::time::interval(self.sync_interval);
        interval.set_missed_tick_behavior(MissedTickBehavior::Delay);

        loop {
            interval.tick().await;

            // Evita solapar un sync periodico con uno forzado desde RPC
            if self
                .sync_in_progress
                .compare_exchange(false, true, Ordering::Acquire, Ordering::Relaxed)
                .is_err()
            {
                tracing::info!("Ciclo de sync programado saltado: sync forzado en progreso");
                continue;
            }

            tracing::info!(
                interval_secs = self.sync_interval.as_secs(),
                "Iniciando ciclo de sincronización"
            );

            let report = run_sync_cycle(&self.api, &self.cache).await;
            self.sync_in_progress.store(false, Ordering::Release);

            if report.success {
                tracing::info!(
                    duration_ms = report.duration_ms,
                    folders_count = report.folders_count,
                    users_count = report.users_count,
                    templates_count = report.templates_count,
                    "Sync completado"
                );
            } else {
                tracing::error!(
                    duration_ms = report.duration_ms,
                    folders_count = report.folders_count,
                    users_count = report.users_count,
                    templates_count = report.templates_count,
                    "Sync FALLIDO"
                );
                self.cache
                    .insert_system_event(
                        "error",
                        "Ciclo de sincronización con Delinea fallido",
                        Some(serde_json::json!({
                            "duration_ms":     report.duration_ms,
                            "folders_count":   report.folders_count,
                            "users_count":     report.users_count,
                            "templates_count": report.templates_count,
                        })),
                    )
                    .await;
            }

            *self.last_report.write().await = Some(report);
        }
    }
}
