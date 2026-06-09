use reqwest::StatusCode;
use serde::Deserialize;
use std::time::Duration;

#[derive(Debug, Deserialize)]
struct TokenResponse {
    #[serde(rename = "accessToken", alias = "access_token")]
    access_token: String,
}

#[allow(dead_code)]
#[derive(Debug, Deserialize)]
struct TemplateRecord {
    id: i64,
    name: String,

    #[serde(rename = "passwordTypeId")]
    password_type_id: Option<i64>,

    #[serde(rename = "concurrencyId")]
    concurrency_id: Option<String>,

    #[serde(default)]
    fields: Vec<TemplateFieldRecord>,
}

#[allow(dead_code)]
#[derive(Debug, Deserialize)]
struct TemplateFieldRecord {
    #[serde(rename = "secretTemplateFieldId")]
    secret_template_field_id: Option<i64>,

    name: Option<String>,

    #[serde(rename = "displayName")]
    display_name: Option<String>,

    description: Option<String>,

    #[serde(rename = "fieldSlugName")]
    field_slug_name: Option<String>,

    #[serde(rename = "isPassword")]
    is_password: Option<bool>,

    #[serde(rename = "isRequired")]
    is_required: Option<bool>,

    #[serde(rename = "isFile")]
    is_file: Option<bool>,

    #[serde(rename = "isNotes")]
    is_notes: Option<bool>,

    #[serde(rename = "isUrl")]
    is_url: Option<bool>,

    #[serde(rename = "isExpirationField")]
    is_expiration_field: Option<bool>,

    #[serde(rename = "isIndexable")]
    is_indexable: Option<bool>,

    #[serde(rename = "hideOnView")]
    hide_on_view: Option<bool>,

    #[serde(rename = "mustEncrypt")]
    must_encrypt: Option<bool>,

    #[serde(rename = "historyLength")]
    history_length: Option<i64>,

    #[serde(rename = "sortOrder")]
    sort_order: Option<i64>,

    #[serde(rename = "passwordTypeFieldId")]
    password_type_field_id: Option<i64>,

    #[serde(rename = "passwordRequirementId")]
    password_requirement_id: Option<i64>,
}

#[derive(Debug, Deserialize)]
struct PagedResponse<T> {
    records: Vec<T>,

    #[serde(default)]
    total: Option<i64>,
}

fn env_var(name: &str) -> String {
    std::env::var(name).unwrap_or_else(|_| panic!("Falta {name} en .env"))
}

#[tokio::test]
#[ignore = "requiere Secret Server real y permisos para leer secret templates"]
async fn test_secret_server_get_templates_from_env() {
    let _ = dotenvy::dotenv();

    let site_url = env_var("DELINEA_SITE_URL");
    let api_base_url = env_var("DELINEA_API_BASE_URL");
    let username = env_var("DELINEA_USERNAME");
    let password = env_var("DELINEA_PASSWORD");
    let domain = std::env::var("DELINEA_DOMAIN").unwrap_or_default();

    let client = reqwest::Client::builder()
        .timeout(Duration::from_secs(30))
        .danger_accept_invalid_certs(true)
        .no_proxy()
        .build()
        .expect("No se pudo construir reqwest client");

    let token_url = format!("{}/oauth2/token", site_url.trim_end_matches('/'));

    let token_response = client
        .post(&token_url)
        .form(&[
            ("grant_type", "password"),
            ("username", username.as_str()),
            ("password", password.as_str()),
            ("domain", domain.as_str()),
        ])
        .send()
        .await
        .expect("No se pudo conectar a /oauth2/token");

    let token_status = token_response.status();
    let token_body = token_response.text().await.unwrap();

    assert_eq!(
        token_status,
        StatusCode::OK,
        "Token falló. Status: {token_status}. Body: {token_body}"
    );

    let token: TokenResponse = serde_json::from_str(&token_body)
        .unwrap_or_else(|e| panic!("No se pudo parsear token: {e}. Body: {token_body}"));

    let templates_url = format!(
        "{}/secret-templates?filter.includeInactive=true&filter.includeSecretCount=false&skip=0&take=1000",
        api_base_url.trim_end_matches('/')
    );

    let templates_response = client
        .get(&templates_url)
        .bearer_auth(&token.access_token)
        .header("Content-Type", "application/json")
        .send()
        .await
        .expect("No se pudo conectar a /secret-templates");

    let templates_status = templates_response.status();
    let templates_body = templates_response.text().await.unwrap();

    assert_eq!(
        templates_status,
        StatusCode::OK,
        "Secret templates falló. Status: {templates_status}. Body: {templates_body}"
    );

    let templates: PagedResponse<TemplateRecord> = serde_json::from_str(&templates_body)
        .unwrap_or_else(|e| {
            panic!("No se pudo parsear secret templates: {e}. Body: {templates_body}")
        });

    println!("Templates recibidos: {}", templates.records.len());
    println!("Total reportado por API: {:?}", templates.total);

    for template in templates.records.iter().take(10) {
        println!(
            "Template id={} name={} fields={}",
            template.id,
            template.name,
            template.fields.len()
        );

        for field in template.fields.iter().take(10) {
            println!(
                "  field id={:?} name={:?} slug={:?} is_password={:?}",
                field.secret_template_field_id,
                field.name,
                field.field_slug_name,
                field.is_password
            );
        }
    }

    assert!(
        templates.records.len() <= 1000,
        "El endpoint devolvió más registros de los esperados para take=1000"
    );
}
