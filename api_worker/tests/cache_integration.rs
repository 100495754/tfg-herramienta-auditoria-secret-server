use api_worker::cache::manager::CacheManager;
use api_worker::delinea::models::DelineaFolder;

use bson::doc;
use mongodb::{Client, options::ClientOptions};

fn mongo_uri() -> String {
    let _ = dotenvy::dotenv();

    std::env::var("MONGO_URI").expect("Falta MONGO_URI en el .env o en variables de entorno")
}

fn db_name() -> String {
    let _ = dotenvy::dotenv();

    std::env::var("MONGO_DB_NAME").unwrap_or_else(|_| "tfg_auditoria".to_owned())
}

fn make_folders() -> Vec<DelineaFolder> {
    vec![
        DelineaFolder {
            id: 1,
            folder_name: "Root".to_owned(),
            folder_path: "\\".to_owned(),
            parent_folder_id: None,
        },
        DelineaFolder {
            id: 2,
            folder_name: "IT".to_owned(),
            folder_path: "\\IT".to_owned(),
            parent_folder_id: Some(1),
        },
        DelineaFolder {
            id: 3,
            folder_name: "Servers".to_owned(),
            folder_path: "\\IT\\Servers".to_owned(),
            parent_folder_id: Some(2),
        },
    ]
}

async fn mongo_collection() -> mongodb::Collection<bson::Document> {
    let uri = mongo_uri();
    let db = db_name();

    let opts = ClientOptions::parse(&uri)
        .await
        .expect("No se pudo parsear MONGO_URI");

    let client = Client::with_options(opts).expect("No se pudo crear el cliente MongoDB");

    client
        .database(&db)
        .collection::<bson::Document>("api_cache")
}

async fn clean_test_folders(col: &mongodb::Collection<bson::Document>) {
    col.delete_many(
        doc! {
            "_id": {
                "$in": ["folder:1", "folder:2", "folder:3"]
            }
        },
        None,
    )
    .await
    .expect("No se pudieron limpiar documentos de test");
}

#[tokio::test]
#[ignore = "requiere MongoDB accesible mediante MONGO_URI en .env"]
async fn test_upsert_folders_persists_correctly() {
    let uri = mongo_uri();
    let db = db_name();

    let cache = CacheManager::new(&uri, &db)
        .await
        .expect("No se pudo conectar a MongoDB");

    let col = mongo_collection().await;

    clean_test_folders(&col).await;

    cache
        .upsert_folders(make_folders())
        .await
        .expect("upsert_folders falló");

    for (id, expected_name) in [
        ("folder:1", "Root"),
        ("folder:2", "IT"),
        ("folder:3", "Servers"),
    ] {
        let doc = col
            .find_one(doc! { "_id": id }, None)
            .await
            .expect("find_one falló")
            .unwrap_or_else(|| panic!("Documento '{id}' no encontrado"));

        assert_eq!(doc.get_str("type").unwrap(), "folder");

        let payload = doc.get_document("payload").unwrap();

        assert_eq!(
            payload.get_str("folderName").unwrap(),
            expected_name,
            "folderName incorrecto para {id}"
        );
    }

    clean_test_folders(&col).await;
}

#[tokio::test]
#[ignore = "requiere MongoDB accesible mediante MONGO_URI en .env"]
async fn test_upsert_is_idempotent() {
    let uri = mongo_uri();
    let db = db_name();

    let cache = CacheManager::new(&uri, &db)
        .await
        .expect("No se pudo conectar a MongoDB");

    let col = mongo_collection().await;

    clean_test_folders(&col).await;

    cache
        .upsert_folders(make_folders())
        .await
        .expect("Primer upsert_folders falló");

    cache
        .upsert_folders(make_folders())
        .await
        .expect("Segundo upsert_folders falló");

    let count = col
        .count_documents(
            doc! {
                "type": "folder",
                "_id": {
                    "$in": ["folder:1", "folder:2", "folder:3"]
                }
            },
            None,
        )
        .await
        .expect("count_documents falló");

    assert_eq!(
        count, 3,
        "Se esperaban exactamente 3 documentos de test, encontrados: {count}"
    );

    clean_test_folders(&col).await;
}
