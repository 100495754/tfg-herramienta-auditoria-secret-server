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
struct RoleRecord {
    #[serde(rename = "roleId", alias = "id")]
    role_id: i64,

    name: String,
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
#[ignore = "requiere Secret Server real y un grupo válido"]
async fn test_secret_server_get_group_roles_from_env() {
    let _ = dotenvy::dotenv();

    let site_url = env_var("DELINEA_SITE_URL");
    let api_base_url = env_var("DELINEA_API_BASE_URL");
    let username = env_var("DELINEA_USERNAME");
    let password = env_var("DELINEA_PASSWORD");
    let domain = std::env::var("DELINEA_DOMAIN").unwrap_or_default();

    let group_id = std::env::var("DELINEA_TEST_GROUP_ID").unwrap_or_else(|_| "139".to_owned());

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

    let group_roles_url = format!(
        "{}/groups/{}/roles?skip=0&take=1000",
        api_base_url.trim_end_matches('/'),
        group_id
    );

    let roles_response = client
        .get(&group_roles_url)
        .bearer_auth(&token.access_token)
        .header("Content-Type", "application/json")
        .send()
        .await
        .expect("No se pudo conectar a /groups/{id}/roles");

    let roles_status = roles_response.status();
    let roles_body = roles_response.text().await.unwrap();

    assert_eq!(
        roles_status,
        StatusCode::OK,
        "Group roles falló. Status: {roles_status}. Body: {roles_body}"
    );

    let roles: PagedResponse<RoleRecord> = serde_json::from_str(&roles_body)
        .unwrap_or_else(|e| panic!("No se pudo parsear group roles: {e}. Body: {roles_body}"));

    println!(
        "Roles recibidos para group_id={group_id}: {}",
        roles.records.len()
    );
    println!("Total reportado por API: {:?}", roles.total);

    for role in roles.records.iter().take(10) {
        println!("{role:#?}");
    }

    assert!(
        roles.records.len() <= 1000,
        "El endpoint devolvió más registros de los esperados para take=1000"
    );
}
