use thiserror::Error;

#[derive(Debug, Error)]
pub enum WorkerError {
    #[error("Error de transporte HTTP: {0}")]
    Http(#[from] reqwest::Error),

    #[error("Delinea devolvió HTTP {status}: {body}")]
    DelineaApi { status: u16, body: String },

    #[error("Token no disponible — llama a authenticate() primero")]
    NoToken,

    #[error("Error de serialización/deserialización: {0}")]
    Serde(#[from] serde_json::Error),

    #[error("{0}")]
    Other(#[from] anyhow::Error),
}

pub type WorkerResult<T> = Result<T, WorkerError>;
