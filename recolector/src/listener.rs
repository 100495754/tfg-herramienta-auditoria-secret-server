use std::error::Error;
use tokio::io::{AsyncBufReadExt, BufReader};
use tokio::net::TcpListener;
use tokio::net::TcpStream;
use tokio::sync::mpsc;

pub struct TcpLogServer {
    pub port: u16,
    pub sender: mpsc::Sender<String>,
}

impl TcpLogServer {
    /// Arranca el listener TCP y acepta conexiones entrantes de logs
    pub async fn start(self) -> Result<(), Box<dyn Error>> {
        let addr = format!("0.0.0.0:{}", self.port);

        // Listener TCP que recibe logs CEF linea a linea
        let listener = TcpListener::bind(&addr).await?;
        println!("---Iniciando Listener----");

        loop {
            let (socket, addr) = listener.accept().await?;
            println!("nueva conexión entrante de {}", addr);

            // Cada conexion escribe en el mismo canal hacia el orquestador
            let tx = self.sender.clone();

            tokio::spawn(async move {
                if let Err(e) = Self::handle_connection(socket, tx).await {
                    eprintln!(
                        "=====Error procesando la conexion con {}: {} =====",
                        addr, e
                    );
                }
            });
        }
    }

    // Lee una conexion TCP y envia solo lineas no vacias al canal interno
    async fn handle_connection(
        socket: TcpStream,
        tx: mpsc::Sender<String>,
    ) -> Result<(), std::io::Error> {
        let mut reader = BufReader::new(socket);
        let mut line = String::new();

        loop {
            line.clear();
            let bytes_read = reader.read_line(&mut line).await?;
            if bytes_read == 0 {
                return Ok(());
            }

            let log_content = line.trim().to_string();

            if !log_content.is_empty() {
                if tx.send(log_content).await.is_err() {
                    println!("receptor cerrado");
                    return Ok(());
                }
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use tokio::io::AsyncWriteExt;
    use tokio::net::TcpListener;
    use tokio::sync::mpsc;

    #[tokio::test]
    async fn handle_connection_sends_non_empty_lines_to_channel() {
        let listener = TcpListener::bind("127.0.0.1:0")
            .await
            .expect("No se pudo abrir listener de test");

        let addr = listener.local_addr().unwrap();

        let (tx, mut rx) = mpsc::channel::<String>(10);

        let server_task = tokio::spawn(async move {
            let (socket, _) = listener.accept().await.unwrap();
            TcpLogServer::handle_connection(socket, tx).await.unwrap();
        });

        let mut client = TcpStream::connect(addr)
            .await
            .expect("No se pudo conectar al listener de test");

        client.write_all(b"primer log\n").await.unwrap();
        client.write_all(b"\n").await.unwrap();
        client
            .write_all(b" segundo log con espacios \n")
            .await
            .unwrap();

        drop(client);

        let first = rx.recv().await.expect("Debe recibirse el primer log");
        let second = rx.recv().await.expect("Debe recibirse el segundo log");

        assert_eq!(first, "primer log");
        assert_eq!(second, "segundo log con espacios");

        assert!(
            rx.recv().await.is_none(),
            "No deben enviarse líneas vacías al canal"
        );

        server_task.await.unwrap();
    }

    #[tokio::test]
    async fn handle_connection_returns_ok_when_client_closes_without_data() {
        let listener = TcpListener::bind("127.0.0.1:0")
            .await
            .expect("No se pudo abrir listener de test");

        let addr = listener.local_addr().unwrap();

        let (tx, mut rx) = mpsc::channel::<String>(10);

        let server_task = tokio::spawn(async move {
            let (socket, _) = listener.accept().await.unwrap();
            TcpLogServer::handle_connection(socket, tx).await
        });

        let client = TcpStream::connect(addr)
            .await
            .expect("No se pudo conectar al listener de test");

        drop(client);

        let result = server_task.await.unwrap();

        assert!(result.is_ok());
        assert!(rx.recv().await.is_none());
    }
}
