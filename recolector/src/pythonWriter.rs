use tokio::io::AsyncWriteExt;
use tokio::net::TcpStream;
use tokio::sync::mpsc;

use crate::auditLog::AuditLog;

pub struct PythonTcpWriter {
    receiver: mpsc::Receiver<AuditLog>,
    host: String,
    port: u16,
}

impl PythonTcpWriter {
    /// Devuelve el writer y el sender que usa el orquestador
    pub fn new(capacity: usize, host: String, port: u16) -> (Self, mpsc::Sender<AuditLog>) {
        let (tx, rx) = mpsc::channel(capacity);
        (
            Self {
                receiver: rx,
                host,
                port,
            },
            tx,
        )
    }

    /// Mantiene abierta la conexion con el analizador Python
    pub async fn run(mut self) {
        let target = format!("{}:{}", self.host, self.port);
        println!(" Intentando conectar con Python en TCP 127.0.0.1:9000 ");

        // Si Python se reinicia, este bucle vuelve a conectar
        loop {
            match TcpStream::connect(&target).await {
                Ok(mut stream) => {
                    println!("Conectado a Python. Tubo TCP de alta velocidad abierto.");

                    // Los logs llegan del orquestador ya parseados
                    while let Some(log) = self.receiver.recv().await {
                        // Cada evento viaja como una linea JSON
                        if let Ok(mut json_str) = serde_json::to_string(&log) {
                            json_str.push('\n');

                            if let Err(e) = stream.write_all(json_str.as_bytes()).await {
                                eprintln!("Se rompió el tubo TCP con Python: {}", e);
                                break;
                            }
                        }
                    }
                }
                Err(_e) => {
                    // Espera breve para no saturar si Python aun no esta listo
                    tokio::time::sleep(tokio::time::Duration::from_secs(2)).await;
                }
            }
        }
    }
}
