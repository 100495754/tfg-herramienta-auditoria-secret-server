use std::sync::Arc;

use api_worker::config::WorkerConfig;
use api_worker::delinea::api_calls::SSApiCalls;
use api_worker::delinea::client::DelineaClient;

#[tokio::test]
#[ignore = "requiere Secret Server real y permisos para leer groups"]
async fn test_api_calls_get_groups() {
    let _ = dotenvy::dotenv();

    let config = WorkerConfig::load();
    let client = Arc::new(DelineaClient::new(&config));

    client
        .authenticate()
        .await
        .expect("No se pudo autenticar contra Secret Server");

    let api = SSApiCalls::new(client);

    let groups = api
        .get_groups()
        .await
        .expect("No se pudieron obtener groups desde SSApiCalls");

    println!("Groups recibidos desde SSApiCalls: {}", groups.len());

    for group in groups.iter().take(10) {
        println!(
            "id={} name={} enabled={:?}",
            group.id, group.name, group.enabled
        );
    }
}

#[tokio::test]
#[ignore = "requiere Secret Server real y un grupo válido"]
async fn test_api_calls_get_group_roles() {
    let _ = dotenvy::dotenv();

    let config = WorkerConfig::load();
    let client = Arc::new(DelineaClient::new(&config));

    client
        .authenticate()
        .await
        .expect("No se pudo autenticar contra Secret Server");

    let api = SSApiCalls::new(client);

    let group_id = std::env::var("DELINEA_TEST_GROUP_ID")
        .unwrap_or_else(|_| "1".to_owned())
        .parse::<i64>()
        .expect("DELINEA_TEST_GROUP_ID debe ser numérico");

    let roles = api
        .get_group_roles(group_id)
        .await
        .expect("No se pudieron obtener roles del grupo desde SSApiCalls");

    println!("Roles recibidos para group_id={group_id}: {}", roles.len());

    for role in roles.iter().take(10) {
        println!("role_id={} name={}", role.role_id, role.name);
    }
}

#[tokio::test]
#[ignore = "requiere Secret Server real y permisos para leer groups y roles"]
async fn test_api_calls_get_all_group_roles() {
    let _ = dotenvy::dotenv();

    let config = WorkerConfig::load();
    let client = Arc::new(DelineaClient::new(&config));

    client
        .authenticate()
        .await
        .expect("No se pudo autenticar contra Secret Server");

    let api = SSApiCalls::new(client);

    let groups = api
        .get_groups()
        .await
        .expect("No se pudieron obtener groups");

    let assignments = api
        .get_all_group_roles(&groups)
        .await
        .expect("No se pudieron obtener group roles");

    println!("Groups: {}", groups.len());
    println!("Group role assignments: {}", assignments.len());

    for assignment in assignments.iter().take(10) {
        println!(
            "group_id={} role_id={} role_name={}",
            assignment.group_id, assignment.role_id, assignment.role_name
        );
    }
}
