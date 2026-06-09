use reqwest::StatusCode;
use serde::Deserialize;
use std::time::Duration;

#[derive(Debug, Deserialize)]
struct FolderRecord {
    id: i64,

    #[serde(rename = "folderName")]
    folder_name: Option<String>,

    #[serde(rename = "folderPath")]
    folder_path: Option<String>,

    #[serde(rename = "parentFolderId")]
    parent_folder_id: Option<i64>,
}

#[derive(Debug, Deserialize)]
struct PagedResponse<T> {
    records: Vec<T>,
}

#[derive(Debug, Deserialize)]
struct TokenResponse {
    access_token: String,
}

fn env_var(name: &str) -> String {
    std::env::var(name).unwrap_or_else(|_| panic!("Falta {name} en .env"))
}

fn site_url() -> String {
    env_var("DELINEA_SITE_URL")
}

fn api_base_url() -> String {
    env_var("DELINEA_API_BASE_URL")
}

#[tokio::test]
#[ignore = "requiere Secret Server real y credenciales válidas"]
async fn test_secret_server_get_folders_from_env() {
    let _ = dotenvy::dotenv();

    let username = env_var("DELINEA_USERNAME");
    let password = env_var("DELINEA_PASSWORD");
    let domain = std::env::var("DELINEA_DOMAIN").unwrap_or_default();

    let client = reqwest::Client::builder()
        .timeout(Duration::from_secs(30))
        .danger_accept_invalid_certs(true)
        .no_proxy()
        .build()
        .expect("No se pudo construir reqwest client");

    let token_url = format!("{}/oauth2/token", site_url().trim_end_matches('/'));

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

    assert!(!token.access_token.is_empty(), "access_token vacío");

    let root_folder_id = std::env::var("DELINEA_ROOT_FOLDER_ID").unwrap_or_else(|_| "3".to_owned());

    let folders_url = format!(
        "{}/folders?filter.parentFolderId={}&take=1000",
        api_base_url().trim_end_matches('/'),
        root_folder_id
    );

    let folders_response = client
        .get(&folders_url)
        .bearer_auth(&token.access_token)
        .header("Content-Type", "application/json")
        .send()
        .await
        .expect("No se pudo conectar a /folders");

    let folders_status = folders_response.status();
    let folders_body = folders_response.text().await.unwrap();

    assert_eq!(
        folders_status,
        StatusCode::OK,
        "Folders falló. Status: {folders_status}. Body: {folders_body}"
    );

    let folders: PagedResponse<FolderRecord> = serde_json::from_str(&folders_body)
        .unwrap_or_else(|e| panic!("No se pudo parsear folders: {e}. Body: {folders_body}"));

    println!("Folders recibidas: {}", folders.records.len());

    for folder in folders.records.iter().take(10) {
        println!("{folder:#?}");
    }
}
