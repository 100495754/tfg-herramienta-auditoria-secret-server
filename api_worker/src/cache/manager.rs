use bson::{DateTime as BsonDateTime, doc, to_bson};

use mongodb::{
    Client, Collection,
    options::{ClientOptions, ReplaceOptions},
};
use serde_json::Value;

use crate::delinea::models::{
    DelineaFolder, DelineaFolderPermission, DelineaGroup, DelineaGroupRoleAssignment,
    DelineaSecretMetadata, DelineaSecretSummary, DelineaTemplate, DelineaUser,
};
use crate::errors::{WorkerError, WorkerResult};

// Cada entidad se guarda por tipo e id de Delinea
// Ejemplo: { _id: "folder:42", type: "folder", payload: {...}, synced_at: ... }

const COLLECTION: &str = "api_cache";
const EVENTS_COLLECTION: &str = "system_events";

#[derive(Clone)]
pub struct CacheManager {
    col: Collection<bson::Document>,
    events_col: Collection<bson::Document>,
}

impl CacheManager {
    /// Abre las colecciones de cache y eventos internos en MongoDB
    pub async fn new(mongo_uri: &str, db_name: &str) -> WorkerResult<Self> {
        let options = ClientOptions::parse(mongo_uri)
            .await
            .map_err(|e| WorkerError::Other(e.into()))?;
        let client = Client::with_options(options).map_err(|e| WorkerError::Other(e.into()))?;
        let db = client.database(db_name);
        Ok(Self {
            col: db.collection(COLLECTION),
            events_col: db.collection(EVENTS_COLLECTION),
        })
    }

    // Upserts por tipo de entidad sincronizada
    /// Guarda carpetas de Delinea en la cache local
    pub async fn upsert_folders(&self, folders: Vec<DelineaFolder>) -> WorkerResult<()> {
        for f in folders {
            let payload = serde_json::to_value(&f).map_err(WorkerError::Serde)?;
            self.upsert(&format!("folder:{}", f.id), "folder", f.id, payload)
                .await?;
        }
        Ok(())
    }

    /// Guarda permisos directos de carpetas en la cache local
    pub async fn upsert_folder_permissions(
        &self,
        permissions: Vec<DelineaFolderPermission>,
    ) -> WorkerResult<()> {
        for permission in permissions {
            let id = format!("folder_permission:{}", permission.id);

            let payload = serde_json::to_value(&permission)?;

            self.upsert(&id, "folder_permission", permission.id, payload)
                .await?;
        }

        Ok(())
    }

    /// Guarda usuarios de Delinea en la cache local
    pub async fn upsert_users(&self, users: Vec<DelineaUser>) -> WorkerResult<()> {
        for u in users {
            let payload = serde_json::to_value(&u).map_err(WorkerError::Serde)?;
            self.upsert(&format!("user:{}", u.id), "user", u.id, payload)
                .await?;
        }
        Ok(())
    }

    /// Guarda plantillas de secretos en la cache local
    pub async fn upsert_templates(&self, templates: Vec<DelineaTemplate>) -> WorkerResult<()> {
        for t in templates {
            let payload = serde_json::to_value(&t).map_err(WorkerError::Serde)?;
            self.upsert(&format!("template:{}", t.id), "template", t.id, payload)
                .await?;
        }
        Ok(())
    }

    /// Guarda el resumen de un secreto consultado por deep-dive
    pub async fn upsert_secret_summary(&self, secret: DelineaSecretSummary) -> WorkerResult<()> {
        let payload = serde_json::to_value(&secret).map_err(WorkerError::Serde)?;
        self.upsert(
            &format!("secret:{}", secret.id),
            "secret",
            secret.id,
            payload,
        )
        .await
    }

    /// Guarda la metadata enriquecida de un secreto
    pub async fn upsert_secret_metadata(
        &self,
        metadata: DelineaSecretMetadata,
    ) -> WorkerResult<()> {
        let id = format!("secret_metadata:{}", metadata.id);
        let payload = serde_json::to_value(&metadata)?;

        self.upsert(&id, "secret_metadata", metadata.id, payload)
            .await?;

        Ok(())
    }

    /// Guarda grupos de Delinea en la cache local
    pub async fn upsert_groups(&self, groups: Vec<DelineaGroup>) -> WorkerResult<()> {
        for group in groups {
            let id = format!("group:{}", group.id);
            let payload = serde_json::to_value(&group)?;

            self.upsert(&id, "group", group.id, payload).await?;
        }

        Ok(())
    }

    /// Guarda la relacion grupo-rol normalizada
    pub async fn upsert_group_roles(
        &self,
        assignments: Vec<DelineaGroupRoleAssignment>,
    ) -> WorkerResult<()> {
        for assignment in assignments {
            let id = format!("group_role:{}:{}", assignment.group_id, assignment.role_id);

            let payload = serde_json::to_value(&assignment)?;

            self.upsert(&id, "group_role", assignment.role_id, payload)
                .await?;
        }

        Ok(())
    }

    /// Inserta un documento de evento en `system_events`
    /// Reutiliza la convencion del recolector y alimenta `/system/events`
    pub async fn insert_system_event(&self, level: &str, message: &str, context: Option<Value>) {
        let context_bson = context
            .and_then(|v| to_bson(&v).ok())
            .unwrap_or(bson::Bson::Null);

        let doc = doc! {
            "timestamp": BsonDateTime::now(),
            "source":    "api_worker",
            "level":     level,
            "message":   message,
            "context":   context_bson,
        };

        if let Err(e) = self.events_col.insert_one(doc, None).await {
            tracing::warn!(error = %e, "No se pudo insertar system_event en MongoDB");
        }
    }

    /// Devuelve true si MongoDB responde, usado por el endpoint /health
    pub async fn ping(&self) -> bool {
        self.col.find_one(doc! {}, None).await.is_ok()
    }

    // Inserta o reemplaza una entidad con el formato canonico de api_cache
    async fn upsert(
        &self,
        id: &str,
        entity_type: &str,
        delinea_id: i64,
        payload: Value,
    ) -> WorkerResult<()> {
        let payload_bson = to_bson(&payload).map_err(|e| WorkerError::Other(e.into()))?;

        let doc = doc! {
            "_id":        id,
            "type":       entity_type,
            "delinea_id": delinea_id,
            "payload":    payload_bson,
            "synced_at":  BsonDateTime::now(),
        };

        let opts = ReplaceOptions::builder().upsert(true).build();
        self.col
            .replace_one(doc! { "_id": id }, doc, opts)
            .await
            .map_err(|e| WorkerError::Other(e.into()))?;

        Ok(())
    }
}
