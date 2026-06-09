use reqwest::StatusCode;
use serde::Deserialize;
use serde_json::Value;
use std::time::Duration;

#[derive(Debug, Deserialize)]
struct TokenResponse {
    #[serde(rename = "accessToken", alias = "access_token")]
    access_token: String,
}

fn env_var(name: &str) -> String {
    std::env::var(name).unwrap_or_else(|_| panic!("Falta {name} en .env"))
}

#[tokio::test]
#[ignore = "requiere Secret Server real y permisos para leer el secreto 361"]
async fn test_secret_server_get_secret_361_from_env() {
    let _ = dotenvy::dotenv();

    let site_url = env_var("DELINEA_SITE_URL");
    let api_base_url = env_var("DELINEA_API_BASE_URL");
    let username = env_var("DELINEA_USERNAME");
    let password = env_var("DELINEA_PASSWORD");
    let domain = std::env::var("DELINEA_DOMAIN").unwrap_or_default();

    let secret_id = 361_i64;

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

    let secret_url = format!(
        "{}/secrets/{}?includeInactive=true",
        api_base_url.trim_end_matches('/'),
        secret_id
    );

    let secret_response = client
        .get(&secret_url)
        .bearer_auth(&token.access_token)
        .header("Content-Type", "application/json")
        .send()
        .await
        .expect("No se pudo conectar a /secrets/{id}");

    let secret_status = secret_response.status();
    let secret_body = secret_response.text().await.unwrap();

    assert_eq!(
        secret_status,
        StatusCode::OK,
        "Get secret falló. Status: {secret_status}. Body: {secret_body}"
    );

    let secret: Value = serde_json::from_str(&secret_body)
        .unwrap_or_else(|e| panic!("No se pudo parsear secret JSON: {e}. Body: {secret_body}"));

    let returned_id = secret
        .get("id")
        .and_then(|v| v.as_i64())
        .expect("La respuesta no contiene campo numérico 'id'");

    assert_eq!(
        returned_id, secret_id,
        "El secreto devuelto no coincide con el ID solicitado"
    );

    println!("Secreto obtenido correctamente");
    println!("id: {:?}", secret.get("id"));
    println!("name: {:?}", secret.get("name"));
    println!("folderId: {:?}", secret.get("folderId"));
    println!("secretTemplateId: {:?}", secret.get("secretTemplateId"));
    println!("active: {:?}", secret.get("active"));
    println!("autoChangeEnabled: {:?}", secret.get("autoChangeEnabled"));
    println!(
        "lastPasswordChangeDate: {:?}",
        secret.get("lastPasswordChangeDate")
    );

    if let Some(items) = secret.get("items").and_then(|v| v.as_array()) {
        println!("items: {}", items.len());

        for item in items.iter().take(20) {
            println!(
                "item fieldId={:?} fieldName={:?} slug={:?} isPassword={:?} isFile={:?} isNotes={:?}",
                item.get("fieldId"),
                item.get("fieldName"),
                item.get("slug"),
                item.get("isPassword"),
                item.get("isFile"),
                item.get("isNotes")
            );
        }
    }
}
