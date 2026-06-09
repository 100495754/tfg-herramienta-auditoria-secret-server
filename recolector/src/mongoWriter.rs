use crate::auditLog::AuditLog;
use mongodb::Collection;

pub struct MongoAsyncWriter {
    pub collection: Collection<AuditLog>,
    pub batch_size: usize,
    pub buffer: Vec<AuditLog>,
}

impl MongoAsyncWriter {
    /// Crea un writer con buffer para insertar logs por lotes
    pub fn new(collection: Collection<AuditLog>, batch_size: usize) -> Self {
        Self {
            collection,
            batch_size,
            buffer: Vec::with_capacity(batch_size),
        }
    }

    /// Acumula logs y los inserta en Mongo al llenar el lote
    pub async fn add_to_batch(&mut self, log: AuditLog) {
        self.buffer.push(log);

        // Mongo recibe lotes para reducir escrituras individuales
        if self.buffer.len() >= self.batch_size {
            self.flush().await;
        }
    }

    /// Inserta en Mongo los logs pendientes aunque el lote no este lleno
    pub async fn flush(&mut self) {
        if self.buffer.is_empty() {
            return;
        }

        println!("==== Insertando {} logs en Mongo ====", self.buffer.len());
        if let Err(e) = self.collection.insert_many(&self.buffer, None).await {
            eprintln!("Error Mongo: {}", e);
            return;
        }

        self.buffer.clear();
    }
}
