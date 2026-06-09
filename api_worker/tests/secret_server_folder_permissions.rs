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
struct FolderPermissionRecord {
    id: i64,

    #[serde(rename = "folderId")]
    folder_id: Option<i64>,

    #[serde(rename = "groupId")]
    group_id: Option<i64>,

    #[serde(rename = "groupName")]
    group_name: Option<String>,

    #[serde(rename = "userId")]
    user_id: Option<i64>,

    #[serde(rename = "userName")]
    user_name: Option<String>,

    #[serde(rename = "folderAccessRoleName")]
    folder_access_role_name: Option<String>,

    #[serde(rename = "secretAccessRoleName")]
    secret_access_role_name: Option<String>,

    #[serde(rename = "breakInheritance")]
    break_inheritance: Option<bool>,
}

#[derive(Debug, Deserialize)]
struct PagedResponse<T> {
    records: Vec<T>,
}

fn env_var(name: &str) -> String {
    std::env::var(name).unwrap_or_else(|_| panic!("Falta {name} en .env"))
}

#[tokio::test]
#[ignore = "requiere Secret Server real y una carpeta válida"]
async fn test_secret_server_get_folder_permissions_from_env() {
    let _ = dotenvy::dotenv();

    let site_url = env_var("DELINEA_SITE_URL");
    let api_base_url = env_var("DELINEA_API_BASE_URL");
    let username = env_var("DELINEA_USERNAME");
    let password = env_var("DELINEA_PASSWORD");
    let domain = std::env::var("DELINEA_DOMAIN").unwrap_or_default();

    let folder_id = std::env::var("DELINEA_TEST_FOLDER_ID").unwrap_or_else(|_| "1".to_owned());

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

    let permissions_url = format!(
        "{}/folder-permissions?filter.folderId={}&take=1000",
        api_base_url.trim_end_matches('/'),
        folder_id
    );

    let permissions_response = client
        .get(&permissions_url)
        .bearer_auth(&token.access_token)
        .header("Content-Type", "application/json")
        .send()
        .await
        .expect("No se pudo conectar a /folder-permissions");

    let permissions_status = permissions_response.status();
    let permissions_body = permissions_response.text().await.unwrap();

    assert_eq!(
        permissions_status,
        StatusCode::OK,
        "Folder permissions falló. Status: {permissions_status}. Body: {permissions_body}"
    );

    let permissions: PagedResponse<FolderPermissionRecord> =
        serde_json::from_str(&permissions_body).unwrap_or_else(|e| {
            panic!("No se pudo parsear folder permissions: {e}. Body: {permissions_body}")
        });

    println!("Permisos recibidos: {}", permissions.records.len());

    for permission in permissions.records.iter().take(10) {
        println!("{permission:#?}");
    }
}
