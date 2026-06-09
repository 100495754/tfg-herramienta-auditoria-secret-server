use mongodb::bson::{DateTime, Document, doc};
use mongodb::options::ClientOptions;
use mongodb::{Client, Collection};
use std::env;
use std::error::Error;
use tokio::sync::mpsc;
use tokio::time::{Duration, MissedTickBehavior};

// Modulos internos del recolector
mod auditLog;
mod cefParser;
mod listener;
mod mongoWriter;
mod pythonWriter;
mod systemStatus;

// Tipos usados por el flujo principal
use crate::auditLog::AuditLog;
use crate::cefParser::{CefParser, LogParser};
use crate::listener::TcpLogServer;
use crate::mongoWriter::MongoAsyncWriter;
use crate::pythonWriter::PythonTcpWriter;
use crate::systemStatus::{
    get_system_status, start_periodic_system_logger, start_system_status_server,
};

// Orquesta el flujo: listener -> parser -> Python/Mongo
pub struct LogOrchestrator {
    pub receiver: mpsc::Receiver<String>,
    pub mongo_writer: MongoAsyncWriter,
    pub python_tx: mpsc::Sender<AuditLog>,
    pub system_events_collection: Collection<Document>,
}

impl LogOrchestrator {
    /// Consume logs raw, los parsea y los envia a Mongo y Python
    pub async fn run(mut self) {
        println!("--- Orquestador iniciado ---");
        let parser = CefParser;
        let mut flush_interval = tokio::time::interval(Duration::from_secs(30));
        flush_interval.set_missed_tick_behavior(MissedTickBehavior::Delay);

        loop {
            tokio::select! {
                maybe_raw_log = self.receiver.recv() => {
                    let Some(raw_log) = maybe_raw_log else {
                        self.mongo_writer.flush().await;
                        break;
                    };
            // Solo se reenvian logs que el parser entiende
            if let Some(audit_log) = parser.parse(&raw_log) {
                // Mongo recibe primero el evento base para proteger la trazabilidad
                self.mongo_writer.add_to_batch(audit_log.clone()).await;
                // Python es hot path; si no puede consumir, no debe frenar Mongo
                if let Err(e) = self.python_tx.try_send(audit_log) {
                    eprintln!("Aviso: no se pudo enviar el log a Python: {}", e);
                    self.record_python_send_error(e.to_string());
                }

            } else {
                eprintln!("\n====== Log ignorado por error de parseo ======\n");
            }
                }
                _ = flush_interval.tick() => {
                    self.mongo_writer.flush().await;
                }
            }
        }
    }

    // Registra caidas de la hot path sin bloquear la cold path
    fn record_python_send_error(&self, error: String) {
        let collection = self.system_events_collection.clone();

        tokio::spawn(async move {
            let doc = doc! {
                "timestamp": DateTime::now(),
                "source": "rust-recolector",
                "level": "warning",
                "event_type": "python_hot_path_unavailable",
                "message": "No se pudo enviar un log al motor Python",
                "details": {
                    "error": error,
                },
            };

            if let Err(e) = collection.insert_one(doc, None).await {
                eprintln!("Error guardando evento interno de Python: {}", e);
            }
        });
    }
}

// Lectura segura de variables de entorno
/// Lee una variable de entorno de texto o usa el valor por defecto
fn env_or_default(key: &str, default: &str) -> String {
    env::var(key).unwrap_or_else(|_| default.to_string())
}

/// Lee un puerto desde entorno y vuelve al valor por defecto si no es valido
fn env_u16(key: &str, default: u16) -> u16 {
    env::var(key)
        .ok()
        .and_then(|v| v.parse::<u16>().ok())
        .unwrap_or(default)
}

/// Lee un tamano desde entorno y vuelve al valor por defecto si no es valido
fn env_usize(key: &str, default: usize) -> usize {
    env::var(key)
        .ok()
        .and_then(|v| v.parse::<usize>().ok())
        .unwrap_or(default)
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    println!("Iniciando sistema de recolección de logs...");

    // Estado inicial para logs y health checks
    let system_status = get_system_status();
    println!(
        "Estado del sistema -> CPU: {:.2}% | RAM: {:.2}% | Disco: {:.2}%",
        system_status.cpu_percent, system_status.ram_percent, system_status.disk_percent
    );

    // Servidor de estado usado por el modulo API
    start_system_status_server("0.0.0.0:9100");

    // Configuracion de puertos y conexiones externas
    let mongo_uri = env_or_default("MONGO_URI", "mongodb://localhost:27017");
    let mongo_db_name = env_or_default("MONGO_DB_NAME", "tfg_auditoria");
    let mongo_collection = env_or_default("MONGO_COLLECTION_EVENTS", "events");
    let mongo_batch_size = env_usize("MONGO_BATCH_SIZE", 100);
    let collector_port = env_u16("COLLECTOR_LISTEN_PORT", 5141);
    let python_host = env_or_default("PYTHON_TCP_HOST", "127.0.0.1");
    let python_port = env_u16("PYTHON_TCP_PORT", 9000);

    // Conexion y colecciones de MongoDB
    let client_options = ClientOptions::parse(&mongo_uri).await?;
    let client = Client::with_options(client_options)?;
    let collection = client
        .database(&mongo_db_name)
        .collection::<AuditLog>(&mongo_collection);

    let system_events_collection = client
        .database(&mongo_db_name)
        .collection::<mongodb::bson::Document>("system_events");

    // Estado del sistema periodico en MongoDB
    start_periodic_system_logger(60, system_events_collection.clone());

    // Canal del listener TCP al orquestador
    let (listener_tx, orchestrator_rx) = mpsc::channel::<String>(100_000);

    // Salidas del orquestador: Mongo y analizador Python
    let mongo_writer = MongoAsyncWriter::new(collection, mongo_batch_size);
    let (python_writer_task, python_tx) = PythonTcpWriter::new(5000, python_host, python_port);

    // Writer TCP a Python en segundo plano
    tokio::spawn(async move {
        python_writer_task.run().await;
    });

    let orchestrator = LogOrchestrator {
        receiver: orchestrator_rx,
        mongo_writer,
        python_tx,
        system_events_collection: system_events_collection.clone(),
    };

    // Orquestador principal en segundo plano
    tokio::spawn(async move {
        orchestrator.run().await;
    });

    // Listener TCP de entrada
    let server = TcpLogServer {
        port: collector_port,
        sender: listener_tx,
    };

    server.start().await?;

    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::Mutex;

    static ENV_LOCK: Mutex<()> = Mutex::new(());

    #[test]
    fn env_u16_returns_default_when_missing() {
        let _guard = ENV_LOCK.lock().unwrap();

        unsafe {
            std::env::remove_var("TEST_COLLECTOR_PORT");
        }

        let value = env_u16("TEST_COLLECTOR_PORT", 5141);

        assert_eq!(value, 5141);
    }

    #[test]
    fn env_u16_parses_valid_value() {
        let _guard = ENV_LOCK.lock().unwrap();

        unsafe {
            std::env::set_var("TEST_COLLECTOR_PORT", "6000");
        }

        let value = env_u16("TEST_COLLECTOR_PORT", 5141);

        assert_eq!(value, 6000);

        unsafe {
            std::env::remove_var("TEST_COLLECTOR_PORT");
        }
    }

    #[test]
    fn env_u16_returns_default_for_invalid_value() {
        let _guard = ENV_LOCK.lock().unwrap();

        unsafe {
            std::env::set_var("TEST_COLLECTOR_PORT", "not-a-port");
        }

        let value = env_u16("TEST_COLLECTOR_PORT", 5141);

        assert_eq!(value, 5141);

        unsafe {
            std::env::remove_var("TEST_COLLECTOR_PORT");
        }
    }

    #[test]
    fn env_usize_returns_default_for_invalid_value() {
        let _guard = ENV_LOCK.lock().unwrap();

        unsafe {
            std::env::set_var("TEST_BATCH_SIZE", "invalid");
        }

        let value = env_usize("TEST_BATCH_SIZE", 100);

        assert_eq!(value, 100);

        unsafe {
            std::env::remove_var("TEST_BATCH_SIZE");
        }
    }

    #[test]
    fn env_or_default_returns_configured_value() {
        let _guard = ENV_LOCK.lock().unwrap();

        unsafe {
            std::env::set_var("TEST_MONGO_DB_NAME", "tfg_test");
        }

        let value = env_or_default("TEST_MONGO_DB_NAME", "tfg_auditoria");

        assert_eq!(value, "tfg_test");

        unsafe {
            std::env::remove_var("TEST_MONGO_DB_NAME");
        }
    }
}
