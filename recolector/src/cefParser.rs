use bson::{DateTime, Document};
use regex::Regex;
use std::sync::OnceLock;

use crate::auditLog::{Actor, AnalysisMetadata, AuditLog, Event, Resource};

pub trait LogParser {
    /// Intenta convertir una linea raw en un AuditLog normalizado
    fn parse(&self, raw_log: &str) -> Option<AuditLog>;
}

pub struct CefParser;

static CEF_REGEX: OnceLock<Regex> = OnceLock::new();
static KV_REGEX: OnceLock<Regex> = OnceLock::new();

impl LogParser for CefParser {
    /// Parsea logs CEF de Delinea y extrae campos utiles para el analisis
    fn parse(&self, raw_log: &str) -> Option<AuditLog> {
        let cef_re = CEF_REGEX.get_or_init(|| {
            Regex::new(r"CEF:\s*\d+\|([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|(.*)")
                .unwrap()
        });

        let kv_re = KV_REGEX.get_or_init(|| Regex::new(r"(?:^|\s)([a-zA-Z0-9_]+)=").unwrap());

        let captures = cef_re.captures(raw_log)?;

        let vendor = captures
            .get(1)
            .map_or("Unknown", |m| m.as_str())
            .to_string();
        let product = captures
            .get(2)
            .map_or("Unknown", |m| m.as_str())
            .to_string();
        let event_code_str = captures.get(4).map_or("0", |m| m.as_str());
        let event_name = captures
            .get(5)
            .map_or("Unknown Event", |m| m.as_str())
            .to_string();
        let severity_str = captures.get(6).map_or("0", |m| m.as_str());
        let extension = captures.get(7).map_or("", |m| m.as_str());

        let event_code = event_code_str.parse::<i32>().unwrap_or(0);
        let severity = severity_str.parse::<i32>().unwrap_or(0);

        let mut features = Document::new();
        let mut actor_ip = String::new();
        let mut actor_user = String::new();
        let mut actor_display = String::new();
        let mut actor_id = 0;
        let mut resource_type = product.clone();
        let mut resource_name = String::new();
        let mut resource_id = 0;

        // Se detectan las claves y se corta cada valor hasta la siguiente clave
        let matches: Vec<_> = kv_re.captures_iter(extension).collect();

        for i in 0..matches.len() {
            let cap = &matches[i];
            let key = cap.get(1).unwrap().as_str();

            // El valor empieza justo despues del signo '='
            let val_start = cap.get(0).unwrap().end();

            // Asi se preservan valores con espacios, como nombres de secretos
            let val_end = if i + 1 < matches.len() {
                matches[i + 1].get(0).unwrap().start()
            } else {
                extension.len()
            };

            let val = extension[val_start..val_end].trim();

            match key {
                "src" => actor_ip = val.to_string(),
                "suser" => actor_user = val.to_string(),
                "suid" => actor_id = val.parse::<i32>().unwrap_or(0),
                "cs4" => actor_display = val.to_string(),
                "fname" => resource_name = val.to_string(),
                "fileType" => resource_type = val.to_string(),
                "fileId" => resource_id = val.parse::<i32>().unwrap_or(0),
                _ => {
                    features.insert(key, val);
                }
            }
        }

        if actor_display.is_empty() {
            actor_display = actor_user.clone();
        }

        Some(AuditLog {
            id: None,
            timestamp: DateTime::now(),

            actor: Actor {
                id: actor_id,
                name: actor_user,
                display_name: actor_display,
                ip: actor_ip,
            },

            event: Event {
                code: event_code,
                action: event_name,
                severity,
                category: vendor,
            },

            resource: Resource {
                resource_type,
                name: resource_name,
                id: resource_id,
            },

            analysis: AnalysisMetadata {
                risk_score: 0.0,
                is_anomaly: false,
                features,
            },
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use bson::Bson;

    #[test]
    fn parse_valid_cef_secret_log() {
        let parser = CefParser;

        let raw = concat!(
            "CEF:0|Delinea|Secret Server|11.7|1001|Secret View|5|",
            "src=192.168.1.50 ",
            "suser=jdoe ",
            "suid=42 ",
            "cs4=John Doe ",
            "fname=prueba ",
            "fileType=Secret ",
            "fileId=20898 ",
            "cs1=extra value"
        );

        let log = parser
            .parse(raw)
            .expect("El log CEF debería parsearse correctamente");

        assert_eq!(log.actor.id, 42);
        assert_eq!(log.actor.name, "jdoe");
        assert_eq!(log.actor.display_name, "John Doe");
        assert_eq!(log.actor.ip, "192.168.1.50");

        assert_eq!(log.event.code, 1001);
        assert_eq!(log.event.action, "Secret View");
        assert_eq!(log.event.severity, 5);
        assert_eq!(log.event.category, "Delinea");

        assert_eq!(log.resource.resource_type, "Secret");
        assert_eq!(log.resource.name, "prueba");
        assert_eq!(log.resource.id, 20898);

        assert_eq!(
            log.analysis.risk_score, 0.0,
            "El recolector no debe calcular riesgo; solo inicializarlo"
        );
        assert!(!log.analysis.is_anomaly);

        assert_eq!(
            log.analysis.features.get("cs1"),
            Some(&Bson::String("extra value".to_string()))
        );
    }

    #[test]
    fn parse_cef_with_spaces_in_values() {
        let parser = CefParser;

        let raw = concat!(
            "CEF:0|Delinea|Secret Server|11.7|2001|Password Displayed|8|",
            "src=10.0.0.10 ",
            "suser=admin ",
            "suid=7 ",
            "cs4=Admin User ",
            "fname=SQL Admin Produccion ",
            "fileType=Secret ",
            "fileId=361"
        );

        let log = parser
            .parse(raw)
            .expect("Debe parsear valores con espacios");

        assert_eq!(log.actor.display_name, "Admin User");
        assert_eq!(log.resource.name, "SQL Admin Produccion");
        assert_eq!(log.resource.id, 361);
        assert_eq!(log.event.action, "Password Displayed");
        assert_eq!(log.event.severity, 8);
    }

    #[test]
    fn parse_invalid_log_returns_none() {
        let parser = CefParser;

        let raw = "esto no es un log CEF válido";

        assert!(
            parser.parse(raw).is_none(),
            "Un log no CEF debe ser ignorado"
        );
    }

    #[test]
    fn parse_missing_optional_fields_uses_defaults() {
        let parser = CefParser;

        let raw = "CEF:0|Delinea|Secret Server|11.7|3001|Login|3|suser=ccog";

        let log = parser
            .parse(raw)
            .expect("Debe parsear aunque falten campos opcionales");

        assert_eq!(log.actor.id, 0);
        assert_eq!(log.actor.name, "ccog");
        assert_eq!(log.actor.display_name, "ccog");
        assert_eq!(log.actor.ip, "");

        assert_eq!(log.resource.name, "");
        assert_eq!(log.resource.id, 0);
        assert_eq!(log.resource.resource_type, "Secret Server");
    }
}
