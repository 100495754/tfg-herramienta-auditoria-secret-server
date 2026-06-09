use reqwest::StatusCode;
use serde::Deserialize;
use std::time::Duration;

#[derive(Debug, Deserialize)]
struct SecretServerTokenResponse {
    access_token: String,

    #[serde(default)]
    token_type: Option<String>,

    #[serde(default)]
    expires_in: Option<i64>,

    #[serde(default)]
    refresh_token: Option<String>,
}

fn env_var(name: &str) -> String {
    std::env::var(name).unwrap_or_else(|_| panic!("Falta la variable {name} en el .env"))
}

fn build_auth_url() -> String {
    let base_url = env_var("DELINEA_BASE_URL");
    let auth_path =
        std::env::var("DELINEA_AUTH_PATH").unwrap_or_else(|_| "/oauth2/token".to_owned());

    format!(
        "{}/{}",
        base_url.trim_end_matches('/'),
        auth_path.trim_start_matches('/')
    )
}

#[tokio::test]
#[ignore = "requiere Secret Server real y credenciales válidas en .env"]
async fn test_secret_server_generates_oauth_token_from_env() {
    let _ = dotenvy::dotenv();

    let username = env_var("DELINEA_USERNAME");
    let password = env_var("DELINEA_PASSWORD");
    let domain = std::env::var("DELINEA_DOMAIN").unwrap_or_default();

    let auth_url = build_auth_url();

    let client = reqwest::Client::builder()
        .timeout(Duration::from_secs(30))
        .danger_accept_invalid_certs(true)
        .no_proxy()
        .build()
        .expect("No se pudo construir el cliente HTTP");

    let params = [
        ("grant_type", "password"),
        ("username", username.as_str()),
        ("password", password.as_str()),
        ("domain", domain.as_str()),
    ];

    let response = client
        .post(&auth_url)
        .header(
            reqwest::header::CONTENT_TYPE,
            "application/x-www-form-urlencoded",
        )
        .form(&params)
        .send()
        .await
        .expect("No se pudo conectar con Secret Server");

    let status = response.status();
    let body = response
        .text()
        .await
        .expect("No se pudo leer la respuesta de Secret Server");

    assert_eq!(
        status,
        StatusCode::OK,
        "Secret Server no devolvió 200 OK. Status: {status}. Body: {body}"
    );

    let token_response: SecretServerTokenResponse = serde_json::from_str(&body)
        .unwrap_or_else(|err| panic!("No se pudo parsear la respuesta JSON: {err}. Body: {body}"));

    assert!(
        !token_response.access_token.trim().is_empty(),
        "Secret Server respondió 200 OK pero access_token venía vacío. Body: {body}"
    );

    if let Some(expires_in) = token_response.expires_in {
        assert!(
            expires_in > 0,
            "expires_in debería ser mayor que 0. Valor recibido: {expires_in}"
        );
    }

    println!("TOKEN OK");
    println!("Token type: {:?}", token_response.token_type);
    println!("Expires in: {:?}", token_response.expires_in);
    println!(
        "Refresh token presente: {}",
        token_response.refresh_token.is_some()
    );
}
