use bson::{DateTime, Document, oid::ObjectId};
use serde::{Deserialize, Serialize};

// Bloques principales del evento normalizado
#[derive(Debug, Serialize, Deserialize, Clone)]
pub struct Actor {
    pub id: i32,
    pub name: String,
    pub display_name: String,
    pub ip: String,
}

#[derive(Debug, Serialize, Deserialize, Clone)]
pub struct Event {
    pub code: i32,
    pub action: String,
    pub severity: i32,
    pub category: String,
}

#[derive(Debug, Serialize, Deserialize, Clone)]
pub struct Resource {
    pub resource_type: String,
    pub name: String,
    pub id: i32,
}

#[derive(Debug, Serialize, Deserialize, Clone)]
pub struct AnalysisMetadata {
    pub risk_score: f64,
    pub is_anomaly: bool,
    pub features: Document,
}

#[derive(Debug, Serialize, Deserialize, Clone)]
pub struct AuditLog {
    // Si id=None, MongoDB genera el _id al insertar
    #[serde(rename = "_id", skip_serializing_if = "Option::is_none")]
    pub id: Option<ObjectId>,

    pub timestamp: DateTime,
    pub actor: Actor,
    pub event: Event,
    pub resource: Resource,
    pub analysis: AnalysisMetadata,
}

impl AuditLog {
    /// Convierte el evento normalizado a documento BSON para Mongo
    pub fn to_dict(&self) -> Result<Document, bson::ser::Error> {
        bson::to_document(self)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use bson::{DateTime, doc};

    fn make_test_log() -> AuditLog {
        AuditLog {
            id: None,
            timestamp: DateTime::now(),
            actor: Actor {
                id: 42,
                name: "jdoe".to_string(),
                display_name: "John Doe".to_string(),
                ip: "192.168.1.50".to_string(),
            },
            event: Event {
                code: 1001,
                action: "Secret View".to_string(),
                severity: 5,
                category: "Delinea".to_string(),
            },
            resource: Resource {
                resource_type: "Secret".to_string(),
                name: "prueba".to_string(),
                id: 20898,
            },
            analysis: AnalysisMetadata {
                risk_score: 0.0,
                is_anomaly: false,
                features: doc! {
                    "cs1": "extra value"
                },
            },
        }
    }

    #[test]
    fn audit_log_serializes_to_bson_document() {
        let log = make_test_log();

        let doc = log.to_dict().expect("AuditLog debe serializarse a BSON");

        assert!(
            doc.get("_id").is_none(),
            "Si id=None no debe serializar _id"
        );

        let actor = doc.get_document("actor").expect("Debe existir actor");
        assert_eq!(actor.get_i32("id").unwrap(), 42);
        assert_eq!(actor.get_str("name").unwrap(), "jdoe");
        assert_eq!(actor.get_str("display_name").unwrap(), "John Doe");
        assert_eq!(actor.get_str("ip").unwrap(), "192.168.1.50");

        let event = doc.get_document("event").expect("Debe existir event");
        assert_eq!(event.get_i32("code").unwrap(), 1001);
        assert_eq!(event.get_str("action").unwrap(), "Secret View");
        assert_eq!(event.get_i32("severity").unwrap(), 5);
        assert_eq!(event.get_str("category").unwrap(), "Delinea");

        let resource = doc.get_document("resource").expect("Debe existir resource");
        assert_eq!(resource.get_str("resource_type").unwrap(), "Secret");
        assert_eq!(resource.get_str("name").unwrap(), "prueba");
        assert_eq!(resource.get_i32("id").unwrap(), 20898);

        let analysis = doc.get_document("analysis").expect("Debe existir analysis");
        assert_eq!(analysis.get_f64("risk_score").unwrap(), 0.0);
        assert!(!analysis.get_bool("is_anomaly").unwrap());
    }

    #[test]
    fn audit_log_can_be_cloned_for_python_and_mongo_paths() {
        let log = make_test_log();

        let cloned = log.clone();

        assert_eq!(cloned.actor.id, log.actor.id);
        assert_eq!(cloned.event.code, log.event.code);
        assert_eq!(cloned.resource.id, log.resource.id);
    }
}
