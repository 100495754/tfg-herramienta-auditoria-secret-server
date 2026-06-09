use std::sync::Arc;
use std::time::{Duration, Instant};

use backoff::ExponentialBackoffBuilder;
use backoff::backoff::Backoff;
use reqwest::{Client, Method};
use serde::Serialize;
use serde::de::DeserializeOwned;
use tokio::sync::RwLock;

use crate::config::WorkerConfig;
use crate::delinea::models::TokenResponse;
use crate::errors::{WorkerError, WorkerResult};

const MAX_ATTEMPTS: u32 = 3;

// Extrae Retry-After cuando Delinea pide esperar antes de reintentar
fn parse_retry_after(resp: &reqwest::Response) -> Option<Duration> {
    resp.headers()
        .get(reqwest::header::RETRY_AFTER)
        .and_then(|v| v.to_str().ok())
        .and_then(|s| s.parse::<u64>().ok())
        .map(Duration::from_secs)
}

// Token OAuth cacheado en memoria
struct TokenInfo {
    access_token: String,
    /// Instante en que el token deja de ser válido
    expires_at: Instant,
}

impl TokenInfo {
    /// Devuelve true si quedan menos de 60 segundos de vida
    fn is_expiring(&self) -> bool {
        self.expires_at.saturating_duration_since(Instant::now()) < Duration::from_secs(60)
    }
}

// Cliente HTTP compartido para todas las llamadas a Secret Server
#[derive(Clone)]
pub struct DelineaClient {
    http: Arc<Client>,
    site_url: Arc<String>,
    api_base_url: Arc<String>,
    username: Arc<String>,
    password: Arc<String>,
    domain: Arc<String>,
    token: Arc<RwLock<Option<TokenInfo>>>,
}

impl DelineaClient {
    /// Construye el cliente HTTP y normaliza las URLs base
    pub fn new(config: &WorkerConfig) -> Self {
        let mut builder = Client::builder().timeout(Duration::from_secs(30));

        if config.delinea_disable_proxy {
            builder = builder.no_proxy();
        }

        if config.delinea_accept_invalid_certs {
            builder = builder.danger_accept_invalid_certs(true);
        }

        let http = builder
            .build()
            .expect("No se pudo construir el cliente HTTP");

        Self {
            http: Arc::new(http),
            site_url: Arc::new(config.delinea_site_url.trim_end_matches('/').to_owned()),
            api_base_url: Arc::new(config.delinea_api_base_url.trim_end_matches('/').to_owned()),
            username: Arc::new(config.delinea_username.clone()),
            password: Arc::new(config.delinea_password.clone()),
            domain: Arc::new(config.delinea_domain.clone()),
            token: Arc::new(RwLock::new(None)),
        }
    }

    /// Obtiene un nuevo token y lo almacena
    pub async fn authenticate(&self) -> WorkerResult<()> {
        let url = format!("{}/oauth2/token", self.site_url);

        let params = [
            ("grant_type", "password"),
            ("username", self.username.as_str()),
            ("password", self.password.as_str()),
            ("domain", self.domain.as_str()),
        ];

        let resp = self.http.post(&url).form(&params).send().await?;
        let token_resp: TokenResponse = self.parse_response(resp).await?;

        let expires_at = Instant::now() + Duration::from_secs(token_resp.expires_in);
        let info = TokenInfo {
            access_token: token_resp.access_token,
            expires_at,
        };

        *self.token.write().await = Some(info);
        Ok(())
    }

    /// Renueva el token si expira en menos de 60 segundos
    pub async fn ensure_valid_token(&self) -> WorkerResult<()> {
        let needs_refresh = {
            let guard = self.token.read().await;
            match &*guard {
                None => true,
                Some(t) => t.is_expiring(),
            }
        };

        if needs_refresh {
            self.authenticate().await?;
        }
        Ok(())
    }

    /// Realiza una peticion autenticada y deserializa la respuesta en `T`
    /// Reintenta hasta MAX_ATTEMPTS veces en errores transitorios
    pub async fn request<T, B>(
        &self,
        method: Method,
        path: &str,
        body: Option<&B>,
    ) -> WorkerResult<T>
    where
        T: DeserializeOwned,
        B: Serialize + ?Sized,
    {
        let url = format!("{}/{}", self.api_base_url, path.trim_start_matches('/'));

        let mut backoff = ExponentialBackoffBuilder::new()
            .with_initial_interval(Duration::from_millis(500))
            .with_multiplier(2.0)
            .with_max_elapsed_time(None)
            .build();

        let mut attempts: u32 = 0;

        loop {
            attempts += 1;

            self.ensure_valid_token().await?;

            let token = {
                let guard = self.token.read().await;
                guard
                    .as_ref()
                    .ok_or(WorkerError::NoToken)?
                    .access_token
                    .clone()
            };

            let mut builder = self.http.request(method.clone(), &url).bearer_auth(token);
            if let Some(b) = body {
                builder = builder.json(b);
            }

            let result = builder.send().await;

            match result {
                Err(e) if e.is_timeout() || e.is_connect() => {
                    if attempts >= MAX_ATTEMPTS {
                        return Err(WorkerError::Http(e));
                    }
                    if let Some(wait) = backoff.next_backoff() {
                        tokio::time::sleep(wait).await;
                    }
                    continue;
                }
                Err(e) => return Err(WorkerError::Http(e)),
                Ok(resp) => {
                    let status = resp.status().as_u16();

                    // Delinea puede pedir pausa explicita con Retry-After
                    if (status == 429 || (500..600).contains(&status)) && attempts < MAX_ATTEMPTS {
                        let wait = parse_retry_after(&resp)
                            .or_else(|| backoff.next_backoff())
                            .unwrap_or(Duration::from_millis(500));
                        tokio::time::sleep(wait).await;
                        continue;
                    }

                    return self.parse_response(resp).await;
                }
            }
        }
    }

    #[cfg(test)]
    /// Crea un cliente con token fijo para pruebas HTTP locales
    pub fn new_for_test(base_url: &str) -> Self {
        let http = Client::builder()
            .timeout(Duration::from_secs(10))
            .no_proxy()
            .build()
            .unwrap();

        let expires_at = Instant::now() + Duration::from_secs(3600);
        let token_info = TokenInfo {
            access_token: "test-token".to_owned(),
            expires_at,
        };

        Self {
            http: Arc::new(http),
            site_url: Arc::new(base_url.trim_end_matches('/').to_owned()),
            api_base_url: Arc::new(base_url.trim_end_matches('/').to_owned()),
            username: Arc::new("test".to_owned()),
            password: Arc::new("test".to_owned()),
            domain: Arc::new("test-domain".to_owned()),
            token: Arc::new(RwLock::new(Some(token_info))),
        }
    }

    /// GET /api/v1/secrets/{id}/summary
    pub async fn get_secret_summary(
        &self,
        id: i32,
    ) -> WorkerResult<crate::delinea::models::DelineaSecretSummary> {
        self.request::<_, ()>(Method::GET, &format!("/secrets/{id}/summary"), None::<&()>)
            .await
    }

    /// GET /api/v1/healthcheck, no requiere token
    pub async fn healthcheck(&self) -> WorkerResult<serde_json::Value> {
        let url = format!("{}/healthcheck", self.api_base_url);
        let resp = self.http.get(&url).send().await?;
        self.parse_response(resp).await
    }

    // Convierte respuestas HTTP correctas o errores de Delinea al tipo del worker
    async fn parse_response<T: DeserializeOwned>(
        &self,
        resp: reqwest::Response,
    ) -> WorkerResult<T> {
        let status = resp.status();

        if status.is_success() {
            Ok(resp.json::<T>().await?)
        } else {
            let body = resp.text().await.unwrap_or_default();
            Err(WorkerError::DelineaApi {
                status: status.as_u16(),
                body,
            })
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use reqwest::Method;
    use serde_json::Value;
    use std::time::Instant;
    use wiremock::matchers::{body_string_contains, header, method, path};
    use wiremock::{Mock, MockServer, ResponseTemplate};

    /// Dos 503 y un 200 en el tercer intento: debe terminar correctamente
    #[tokio::test]
    async fn retries_503_twice_then_succeeds() {
        let server = MockServer::start().await;

        Mock::given(method("GET"))
            .and(path("/secrets/1/summary"))
            .respond_with(ResponseTemplate::new(503).set_body_string("unavailable"))
            .up_to_n_times(2)
            .mount(&server)
            .await;

        Mock::given(method("GET"))
            .and(path("/secrets/1/summary"))
            .respond_with(ResponseTemplate::new(200).set_body_json(serde_json::json!({
                "id": 1,
                "name": "prod-db",
                "folderId": null,
                "lastPasswordChangeDate": null,
                "autoChangeEnabled": false,
                "heartbeatStatus": null
            })))
            .mount(&server)
            .await;

        let client = DelineaClient::new_for_test(&server.uri());
        let result = client
            .request::<Value, ()>(Method::GET, "/secrets/1/summary", None::<&()>)
            .await;

        assert!(result.is_ok(), "expected Ok, got {result:?}");
    }

    /// Un 429 con `Retry-After: 2`: debe esperar al menos 2 s y reintentar
    #[tokio::test]
    async fn respects_retry_after_on_429() {
        let server = MockServer::start().await;

        Mock::given(method("GET"))
            .and(path("/secrets/2/summary"))
            .respond_with(
                ResponseTemplate::new(429)
                    .append_header("Retry-After", "2")
                    .set_body_string("rate limited"),
            )
            .up_to_n_times(1)
            .mount(&server)
            .await;

        Mock::given(method("GET"))
            .and(path("/secrets/2/summary"))
            .respond_with(ResponseTemplate::new(200).set_body_json(serde_json::json!({
                "id": 2,
                "name": "some-secret",
                "folderId": null,
                "lastPasswordChangeDate": null,
                "autoChangeEnabled": false,
                "heartbeatStatus": null
            })))
            .mount(&server)
            .await;

        let client = DelineaClient::new_for_test(&server.uri());
        let before = Instant::now();
        let result = client
            .request::<Value, ()>(Method::GET, "/secrets/2/summary", None::<&()>)
            .await;
        let elapsed = before.elapsed();

        assert!(result.is_ok(), "expected Ok, got {result:?}");
        assert!(
            elapsed >= Duration::from_secs(2),
            "expected ≥2s wait, got {elapsed:?}"
        );
    }

    #[tokio::test]
    async fn authenticate_posts_form_with_domain() {
        let server = MockServer::start().await;

        Mock::given(method("POST"))
            .and(path("/oauth2/token"))
            .and(header("content-type", "application/x-www-form-urlencoded"))
            .and(body_string_contains("grant_type=password"))
            .and(body_string_contains("username=test"))
            .and(body_string_contains("password=test"))
            .and(body_string_contains("domain=test-domain"))
            .respond_with(ResponseTemplate::new(200).set_body_json(serde_json::json!({
                "accessToken": "mock-token",
                "expiresIn": 3600,
                "tokenType": "Bearer",
                "refreshToken": null
            })))
            .mount(&server)
            .await;

        let client = DelineaClient {
            http: Arc::new(
                Client::builder()
                    .timeout(Duration::from_secs(10))
                    .no_proxy()
                    .build()
                    .unwrap(),
            ),
            site_url: Arc::new(server.uri()),
            api_base_url: Arc::new(server.uri()),
            username: Arc::new("test".to_owned()),
            password: Arc::new("test".to_owned()),
            domain: Arc::new("test-domain".to_owned()),
            token: Arc::new(RwLock::new(None)),
        };

        let result = client.authenticate().await;

        assert!(result.is_ok(), "expected Ok, got {result:?}");

        let guard = client.token.read().await;
        let token = guard.as_ref().expect("token no guardado");

        assert_eq!(token.access_token, "mock-token");
    }
}
