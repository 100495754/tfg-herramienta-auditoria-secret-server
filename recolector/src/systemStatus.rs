use std::collections::HashMap;
use std::fs::{OpenOptions, create_dir_all};
use std::io::{Read, Write};
use std::net::{TcpListener, TcpStream};
use std::path::Path;
use std::sync::{Arc, Mutex};
use std::thread;
use std::time::Duration;

use mongodb::Collection;
use mongodb::bson::{DateTime, Document, doc};

use chrono::Local;
use serde::Serialize;
use sysinfo::{Disks, System};

const CPU_WARNING_THRESHOLD: f32 = 85.0;
const RAM_WARNING_THRESHOLD: f32 = 80.0;
const DISK_WARNING_THRESHOLD: f32 = 90.0;

#[derive(Debug, Clone, Serialize)]
pub struct SystemStatus {
    pub cpu_percent: f32,
    pub ram_percent: f32,
    pub disk_percent: f32,
}

// Selecciona el punto de montaje principal segun el sistema operativo
fn get_disk_mount() -> &'static str {
    if cfg!(target_os = "windows") {
        "C:\\"
    } else {
        "/"
    }
}

/// Obtiene uso actual de CPU, RAM y disco
pub fn get_system_status() -> SystemStatus {
    let mut system = System::new_all();

    // Dos refrescos dan una medida de CPU mas estable
    system.refresh_all();
    thread::sleep(Duration::from_secs(1));
    system.refresh_all();

    let cpu_percent = system.global_cpu_usage();

    let total_memory = system.total_memory() as f32;
    let used_memory = system.used_memory() as f32;
    let ram_percent = if total_memory > 0.0 {
        (used_memory / total_memory) * 100.0
    } else {
        0.0
    };

    let disks = Disks::new_with_refreshed_list();
    let mount = Path::new(get_disk_mount());

    let mut disk_percent = 0.0_f32;
    for disk in disks.list() {
        if disk.mount_point() == mount {
            let total = disk.total_space() as f32;
            let available = disk.available_space() as f32;
            let used = total - available;

            disk_percent = if total > 0.0 {
                (used / total) * 100.0
            } else {
                0.0
            };
            break;
        }
    }

    SystemStatus {
        cpu_percent,
        ram_percent,
        disk_percent,
    }
}

// Crea la carpeta local de logs de estado si no existe
fn ensure_log_dir() {
    let _ = create_dir_all("system_status_logs");
}

// Construye la ruta diaria del fichero de estado del sistema
fn get_daily_log_path() -> String {
    let date = Local::now().format("%Y-%m-%d").to_string();
    format!("system_status_logs/system_status_{}.txt", date)
}

/// Anade una muestra de estado al fichero diario
pub fn append_system_status_to_file(status: &SystemStatus) -> std::io::Result<()> {
    ensure_log_dir();

    let timestamp = Local::now().format("%Y-%m-%dT%H:%M:%S").to_string();
    let line = format!(
        "[{}] CPU={:.2}% | RAM={:.2}% | DISK={:.2}%\n",
        timestamp, status.cpu_percent, status.ram_percent, status.disk_percent
    );

    let mut file = OpenOptions::new()
        .create(true)
        .append(true)
        .open(get_daily_log_path())?;

    file.write_all(line.as_bytes())?;
    Ok(())
}

/// Arranca la tarea periodica que guarda estado y alertas de sistema
pub fn start_periodic_system_logger(interval_seconds: u64, collection: Collection<Document>) {
    // Evita repetir la misma alerta en cada intervalo
    let warning_state = Arc::new(Mutex::new(HashMap::from([
        ("high_cpu".to_string(), false),
        ("high_ram".to_string(), false),
        ("high_disk".to_string(), false),
    ])));

    tokio::spawn(async move {
        println!("Tarea de monitorización Rust iniciada.");

        loop {
            let status = get_system_status();

            if let Err(e) = append_system_status_to_file(&status) {
                eprintln!("Error guardando estado del sistema: {}", e);
            }

            println!(
                "Estado del sistema -> CPU: {:.2}% | RAM: {:.2}% | Disco: {:.2}%",
                status.cpu_percent, status.ram_percent, status.disk_percent
            );

            let checks = vec![
                (
                    "high_cpu",
                    status.cpu_percent > CPU_WARNING_THRESHOLD,
                    "CPU usage exceeded threshold",
                    doc! {
                        "cpu_percent": status.cpu_percent as f64,
                        "threshold": CPU_WARNING_THRESHOLD as f64
                    },
                ),
                (
                    "high_ram",
                    status.ram_percent > RAM_WARNING_THRESHOLD,
                    "RAM usage exceeded threshold",
                    doc! {
                        "ram_percent": status.ram_percent as f64,
                        "threshold": RAM_WARNING_THRESHOLD as f64
                    },
                ),
                (
                    "high_disk",
                    status.disk_percent > DISK_WARNING_THRESHOLD,
                    "Disk usage exceeded threshold",
                    doc! {
                        "disk_percent": status.disk_percent as f64,
                        "threshold": DISK_WARNING_THRESHOLD as f64
                    },
                ),
            ];

            let events_to_save = {
                let mut state = warning_state.lock().unwrap();
                let mut events = Vec::new();

                for (event_type, triggered, message, details) in checks {
                    let was_active = *state.get(event_type).unwrap_or(&false);

                    // Solo se guarda el cambio: alerta nueva o recuperacion
                    if triggered && !was_active {
                        state.insert(event_type.to_string(), true);
                        events.push((
                            "warning".to_string(),
                            event_type.to_string(),
                            message.to_string(),
                            details.clone(),
                        ));
                    } else if !triggered && was_active {
                        state.insert(event_type.to_string(), false);
                        events.push((
                            "info".to_string(),
                            format!("{}_recovered", event_type),
                            format!("{} recovered", event_type),
                            details.clone(),
                        ));
                    }
                }

                events
            };

            for (level, event_type, message, details) in events_to_save {
                save_system_event(
                    &collection,
                    "rust-recolector",
                    &level,
                    &event_type,
                    &message,
                    details,
                )
                .await;
            }

            tokio::time::sleep(Duration::from_secs(interval_seconds)).await;
        }
    });
}

// Protocolo simple para health interno: GET_STATUS -> JSON
// Atiende una conexion del servidor de estado interno
fn handle_client(mut stream: TcpStream) {
    let mut buffer = [0u8; 1024];

    match stream.read(&mut buffer) {
        Ok(size) => {
            let request = String::from_utf8_lossy(&buffer[..size]).trim().to_string();

            if request == "GET_STATUS" {
                let status = get_system_status();

                #[derive(Serialize)]
                struct Response {
                    source: &'static str,
                    timestamp: String,
                    status: SystemStatus,
                }

                let response = Response {
                    source: "rust-recolector",
                    timestamp: Local::now().format("%Y-%m-%dT%H:%M:%S").to_string(),
                    status,
                };

                match serde_json::to_string(&response) {
                    Ok(json) => {
                        let _ = stream.write_all(format!("{}\n", json).as_bytes());
                    }
                    Err(e) => {
                        let _ = stream.write_all(
                            format!(r#"{{"error":"serialization_error","detail":"{}"}}"#, e)
                                .as_bytes(),
                        );
                    }
                }
            } else {
                let _ = stream.write_all(br#"{"error":"unknown_command"}"#);
            }
        }
        Err(e) => {
            eprintln!("Error leyendo del cliente: {}", e);
        }
    }
}

/// Arranca el servidor TCP interno de estado del recolector
pub fn start_system_status_server(bind_addr: &str) {
    let bind_addr = bind_addr.to_string();

    // Servidor bloqueante en hilo separado para no interferir con Tokio
    thread::spawn(move || {
        let listener = TcpListener::bind(&bind_addr).unwrap_or_else(|e| {
            panic!(
                "No se pudo iniciar servidor de estado en {}: {}",
                bind_addr, e
            )
        });

        println!("Servidor de estado Rust escuchando en {}", bind_addr);

        for stream in listener.incoming() {
            match stream {
                Ok(stream) => {
                    thread::spawn(move || handle_client(stream));
                }
                Err(e) => {
                    eprintln!("Error aceptando conexión: {}", e);
                }
            }
        }
    });
}

// Guarda un evento de sistema en MongoDB sin interrumpir la monitorizacion
async fn save_system_event(
    collection: &Collection<Document>,
    source: &str,
    level: &str,
    event_type: &str,
    message: &str,
    details: Document,
) {
    let doc = doc! {
        "timestamp": DateTime::now(),
        "source": source,
        "level": level,
        "event_type": event_type,
        "message": message,
        "details": details,
    };

    if let Err(e) = collection.insert_one(doc, None).await {
        eprintln!("Error guardando system_event en Mongo: {}", e);
    }
}
