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
struct UserRecord {
    id: i64,

    #[serde(rename = "userName")]
    user_name: String,

    #[serde(rename = "displayName")]
    display_name: Option<String>,

    #[serde(rename = "emailAddress")]
    email_address: Option<String>,

    #[serde(rename = "domainId")]
    domain_id: Option<i64>,

    #[serde(rename = "domainName")]
    domain_name: Option<String>,

    enabled: Option<bool>,

    #[serde(rename = "isApplicationAccount")]
    is_application_account: Option<bool>,

    #[serde(rename = "isLockedOut")]
    is_locked_out: Option<bool>,

    #[serde(rename = "lastLogin")]
    last_login: Option<String>,

    #[serde(rename = "loginFailures")]
    login_failures: Option<i64>,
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
#[ignore = "requiere Secret Server real y permisos para leer usuarios"]
async fn test_secret_server_get_users_from_env() {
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

    let users_url = format!(
        "{}/users?filter.includeInactive=true&skip=0&take=1000",
        api_base_url.trim_end_matches('/')
    );

    let users_response = client
        .get(&users_url)
        .bearer_auth(&token.access_token)
        .header("Content-Type", "application/json")
        .send()
        .await
        .expect("No se pudo conectar a /users");

    let users_status = users_response.status();
    let users_body = users_response.text().await.unwrap();

    assert_eq!(
        users_status,
        StatusCode::OK,
        "Users falló. Status: {users_status}. Body: {users_body}"
    );

    let users: PagedResponse<UserRecord> = serde_json::from_str(&users_body)
        .unwrap_or_else(|e| panic!("No se pudo parsear users: {e}. Body: {users_body}"));

    println!("Usuarios recibidos: {}", users.records.len());
    println!("Total reportado por API: {:?}", users.total);

    for user in users.records.iter().take(10) {
        println!("{user:#?}");
    }

    assert!(
        users.records.len() <= 1000,
        "El endpoint devolvió más registros de los esperados para take=1000"
    );
}
