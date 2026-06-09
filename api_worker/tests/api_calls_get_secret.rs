use std::sync::Arc;

use api_worker::config::WorkerConfig;
use api_worker::delinea::api_calls::SSApiCalls;
use api_worker::delinea::client::DelineaClient;

#[tokio::test]
#[ignore = "requiere Secret Server real y permisos para leer el secreto 361"]
async fn test_api_calls_get_secret_by_id_361() {
    let _ = dotenvy::dotenv();

    let config = WorkerConfig::load();
    let client = Arc::new(DelineaClient::new(&config));

    client
        .authenticate()
        .await
        .expect("No se pudo autenticar contra Secret Server");

    let api = SSApiCalls::new(client);

    let secret_id = 361_i64;

    let secret = api
        .get_secret_by_id(secret_id)
        .await
        .expect("No se pudo obtener el secreto por ID desde SSApiCalls");

    let returned_id = secret
        .get("id")
        .and_then(|v| v.as_i64())
        .expect("La respuesta no contiene campo numérico 'id'");

    assert_eq!(returned_id, secret_id);

    println!("SSApiCalls::get_secret_by_id OK");
    println!("id: {:?}", secret.get("id"));
    println!("name: {:?}", secret.get("name"));
    println!("folderId: {:?}", secret.get("folderId"));
    println!("secretTemplateId: {:?}", secret.get("secretTemplateId"));
}
