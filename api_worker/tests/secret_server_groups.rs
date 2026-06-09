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
#[serde(rename_all = "camelCase")]
struct GroupRecord {
    id: i64,
    name: String,

    #[serde(default)]
    enabled: Option<bool>,

    #[serde(default)]
    domain_id: Option<i64>,

    #[serde(default)]
    domain_name: Option<String>,

    #[serde(default)]
    domain_guid: Option<String>,

    #[serde(default)]
    group_type: Option<String>,

    #[serde(default)]
    is_platform: Option<bool>,

    #[serde(default)]
    member_count: Option<i64>,

    #[serde(default)]
    synchronized: Option<bool>,

    #[serde(default)]
    synchronize_now: Option<bool>,

    #[serde(default)]
    created: Option<String>,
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
#[ignore = "requiere Secret Server real y permisos para leer groups"]
async fn test_secret_server_get_groups_from_env() {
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

    let groups_url = format!(
        "{}/groups?filter.includeInactive=true&skip=0&take=1000",
        api_base_url.trim_end_matches('/')
    );

    let groups_response = client
        .get(&groups_url)
        .bearer_auth(&token.access_token)
        .header("Content-Type", "application/json")
        .send()
        .await
        .expect("No se pudo conectar a /groups");

    let groups_status = groups_response.status();
    let groups_body = groups_response.text().await.unwrap();

    assert_eq!(
        groups_status,
        StatusCode::OK,
        "Groups falló. Status: {groups_status}. Body: {groups_body}"
    );

    let groups: PagedResponse<GroupRecord> = serde_json::from_str(&groups_body)
        .unwrap_or_else(|e| panic!("No se pudo parsear groups: {e}. Body: {groups_body}"));

    println!("Groups recibidos: {}", groups.records.len());
    println!("Total reportado por API: {:?}", groups.total);

    for group in groups.records.iter().take(10) {
        println!("{group:#?}");
    }

    assert!(
        groups.records.len() <= 1000,
        "El endpoint devolvió más registros de los esperados para take=1000"
    );
}
