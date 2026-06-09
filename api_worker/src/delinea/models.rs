use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Deserialize, Serialize)]
pub struct DelineaPagedResponse<T> {
    pub records: Vec<T>,

    #[serde(default)]
    pub total: Option<i64>,
}

// Autenticacion
#[derive(Debug, Clone, Deserialize, Serialize)]
pub struct TokenResponse {
    #[serde(rename = "accessToken", alias = "access_token")]
    pub access_token: String,

    #[serde(rename = "expiresIn", alias = "expires_in")]
    pub expires_in: u64,

    #[serde(rename = "refreshToken", alias = "refresh_token")]
    pub refresh_token: Option<String>,

    #[serde(rename = "tokenType", alias = "token_type")]
    pub token_type: String,
}

// Carpetas
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct DelineaFolder {
    pub id: i64,
    pub folder_name: String,
    pub folder_path: String,
    pub parent_folder_id: Option<i64>,
}

#[derive(Debug, Clone, Deserialize, Serialize)]
pub struct DelineaFolderPermission {
    pub id: i64,

    #[serde(rename = "folderId")]
    pub folder_id: Option<i64>,

    #[serde(rename = "groupId")]
    pub group_id: Option<i64>,

    #[serde(rename = "groupName")]
    pub group_name: Option<String>,

    #[serde(rename = "userId")]
    pub user_id: Option<i64>,

    #[serde(rename = "userName")]
    pub user_name: Option<String>,

    #[serde(rename = "folderAccessRoleName")]
    pub folder_access_role_name: Option<String>,

    #[serde(rename = "secretAccessRoleName")]
    pub secret_access_role_name: Option<String>,

    #[serde(rename = "breakInheritance")]
    pub break_inheritance: Option<bool>,
}

// Usuarios
#[derive(Debug, Clone, Deserialize, Serialize)]
pub struct DelineaUser {
    pub id: i64,

    #[serde(rename = "userName")]
    pub user_name: String,

    #[serde(rename = "displayName")]
    pub display_name: Option<String>,

    #[serde(rename = "emailAddress")]
    pub email_address: Option<String>,

    #[serde(rename = "domainId")]
    pub domain_id: Option<i64>,

    #[serde(rename = "domainName")]
    pub domain_name: Option<String>,

    #[serde(default)]
    pub enabled: Option<bool>,

    #[serde(rename = "isApplicationAccount")]
    pub is_application_account: Option<bool>,

    #[serde(rename = "isLockedOut")]
    pub is_locked_out: Option<bool>,

    #[serde(rename = "lastLogin")]
    pub last_login: Option<String>,

    #[serde(rename = "loginFailures")]
    pub login_failures: Option<i64>,
}

// Grupos
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct DelineaGroup {
    pub id: i64,
    pub name: String,

    #[serde(default)]
    pub enabled: Option<bool>,

    #[serde(default)]
    pub domain_id: Option<i64>,

    #[serde(default)]
    pub domain_name: Option<String>,

    #[serde(default)]
    pub domain_guid: Option<String>,

    #[serde(default)]
    pub group_type: Option<String>,

    #[serde(default)]
    pub is_platform: Option<bool>,

    #[serde(default)]
    pub member_count: Option<i64>,

    #[serde(default)]
    pub synchronized: Option<bool>,

    #[serde(default)]
    pub synchronize_now: Option<bool>,

    #[serde(default)]
    pub created: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct DelineaGroupRole {
    #[serde(rename = "roleId", alias = "id")]
    pub role_id: i64,

    pub name: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DelineaGroupRoleAssignment {
    pub group_id: i64,
    pub role_id: i64,
    pub role_name: String,
}

// Plantillas
#[derive(Debug, Clone, Deserialize, Serialize)]
pub struct DelineaTemplate {
    pub id: i64,
    pub name: String,

    #[serde(rename = "passwordTypeId")]
    pub password_type_id: Option<i64>,

    #[serde(rename = "concurrencyId")]
    pub concurrency_id: Option<String>,

    #[serde(default)]
    pub fields: Vec<DelineaTemplateField>,
}

#[derive(Debug, Clone, Deserialize, Serialize)]
pub struct DelineaTemplateField {
    #[serde(rename = "secretTemplateFieldId")]
    pub secret_template_field_id: Option<i64>,

    pub name: Option<String>,

    #[serde(rename = "displayName")]
    pub display_name: Option<String>,

    pub description: Option<String>,

    #[serde(rename = "fieldSlugName")]
    pub field_slug_name: Option<String>,

    #[serde(rename = "isPassword")]
    pub is_password: Option<bool>,

    #[serde(rename = "isRequired")]
    pub is_required: Option<bool>,

    #[serde(rename = "isFile")]
    pub is_file: Option<bool>,

    #[serde(rename = "isNotes")]
    pub is_notes: Option<bool>,

    #[serde(rename = "isUrl")]
    pub is_url: Option<bool>,

    #[serde(rename = "isExpirationField")]
    pub is_expiration_field: Option<bool>,

    #[serde(rename = "isIndexable")]
    pub is_indexable: Option<bool>,

    #[serde(rename = "hideOnView")]
    pub hide_on_view: Option<bool>,

    #[serde(rename = "mustEncrypt")]
    pub must_encrypt: Option<bool>,

    #[serde(rename = "historyLength")]
    pub history_length: Option<i64>,

    #[serde(rename = "sortOrder")]
    pub sort_order: Option<i64>,

    #[serde(rename = "passwordTypeFieldId")]
    pub password_type_field_id: Option<i64>,

    #[serde(rename = "passwordRequirementId")]
    pub password_requirement_id: Option<i64>,
}

// Secretos
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct DelineaSecretSummary {
    pub id: i64,
    pub name: String,
    pub folder_id: Option<i64>,
    pub last_password_change_date: Option<String>,
    pub auto_change_enabled: bool,
    pub heartbeat_status: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DelineaSecretMetadata {
    pub id: i64,

    pub name: Option<String>,

    #[serde(rename = "folderId")]
    pub folder_id: Option<i64>,

    #[serde(rename = "folderPath")]
    pub folder_path: Option<String>,

    #[serde(rename = "secretTemplateId")]
    pub secret_template_id: Option<i64>,

    #[serde(rename = "secretTemplateName")]
    pub secret_template_name: Option<String>,

    pub active: Option<bool>,

    #[serde(rename = "autoChangeEnabled")]
    pub auto_change_enabled: Option<bool>,

    #[serde(rename = "lastPasswordChangeDate")]
    pub last_password_change_date: Option<String>,

    #[serde(rename = "heartbeatStatus")]
    pub heartbeat_status: Option<String>,
}

/// Extrae metadata estable desde una respuesta JSON flexible
pub fn secret_metadata_from_value(value: &serde_json::Value) -> Option<DelineaSecretMetadata> {
    // Deep-dive devuelve JSON flexible; aqui solo se extraen campos utiles
    Some(DelineaSecretMetadata {
        id: value.get("id")?.as_i64()?,

        name: value
            .get("name")
            .and_then(|v| v.as_str())
            .map(str::to_owned),

        folder_id: value.get("folderId").and_then(|v| v.as_i64()),

        folder_path: value
            .get("folderPath")
            .and_then(|v| v.as_str())
            .map(str::to_owned),

        secret_template_id: value.get("secretTemplateId").and_then(|v| v.as_i64()),

        secret_template_name: value
            .get("secretTemplateName")
            .and_then(|v| v.as_str())
            .map(str::to_owned),

        active: value.get("active").and_then(|v| v.as_bool()),

        auto_change_enabled: value.get("autoChangeEnabled").and_then(|v| v.as_bool()),

        last_password_change_date: value
            .get("lastPasswordChangeDate")
            .and_then(|v| v.as_str())
            .map(str::to_owned),

        heartbeat_status: value
            .get("heartbeatStatus")
            .and_then(|v| v.as_str())
            .map(str::to_owned),
    })
}
#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn deserialize_token_response() {
        let json = r#"{
            "accessToken": "eyJhbGciOiJSUzI1NiJ9.abc",
            "expiresIn": 3600,
            "refreshToken": "refresh-xyz",
            "tokenType": "Bearer"
        }"#;
        let t: TokenResponse = serde_json::from_str(json).unwrap();
        assert_eq!(t.access_token, "eyJhbGciOiJSUzI1NiJ9.abc");
        assert_eq!(t.expires_in, 3600);
        assert_eq!(t.refresh_token.as_deref(), Some("refresh-xyz"));
        assert_eq!(t.token_type, "Bearer");
    }

    #[test]
    fn deserialize_folder() {
        let json = r#"{
            "id": 42,
            "folderName": "IT-Infrastructure",
            "folderPath": "\\IT\\IT-Infrastructure",
            "parentFolderId": 1
        }"#;
        let f: DelineaFolder = serde_json::from_str(json).unwrap();
        assert_eq!(f.id, 42);
        assert_eq!(f.folder_name, "IT-Infrastructure");
        assert_eq!(f.folder_path, "\\IT\\IT-Infrastructure");
        assert_eq!(f.parent_folder_id, Some(1));
    }

    #[test]
    fn deserialize_folder_without_parent() {
        let json = r#"{
            "id": 1,
            "folderName": "Root",
            "folderPath": "\\",
            "parentFolderId": null
        }"#;
        let f: DelineaFolder = serde_json::from_str(json).unwrap();
        assert!(f.parent_folder_id.is_none());
    }

    #[test]
    fn deserialize_user() {
        let json = r#"
        {
            "id": 42,
            "userName": "jdoe",
            "displayName": "John Doe",
            "emailAddress": "jdoe@example.com",
            "domainId": -1,
            "domainName": "Local",
            "enabled": true,
            "isApplicationAccount": false,
            "isLockedOut": false,
            "lastLogin": "2026-05-11T10:00:00Z",
            "loginFailures": 0
        }
        "#;

        let u: DelineaUser = serde_json::from_str(json).unwrap();

        assert_eq!(u.id, 42);
        assert_eq!(u.user_name, "jdoe");
        assert_eq!(u.display_name.as_deref(), Some("John Doe"));
        assert_eq!(u.email_address.as_deref(), Some("jdoe@example.com"));
        assert_eq!(u.domain_id, Some(-1));
        assert_eq!(u.domain_name.as_deref(), Some("Local"));
        assert_eq!(u.enabled, Some(true));
        assert_eq!(u.is_application_account, Some(false));
        assert_eq!(u.is_locked_out, Some(false));
        assert_eq!(u.login_failures, Some(0));
    }

    #[test]
    fn deserialize_template_with_fields() {
        let json = r#"
        {
            "id": 6001,
            "name": "Windows Account",
            "passwordTypeId": 2,
            "concurrencyId": "abc-123",
            "fields": [
                {
                    "secretTemplateFieldId": 10,
                    "name": "Username",
                    "displayName": "Username",
                    "fieldSlugName": "username",
                    "isPassword": false,
                    "isRequired": true,
                    "isFile": false,
                    "isNotes": false,
                    "isUrl": false,
                    "isExpirationField": false,
                    "isIndexable": true,
                    "hideOnView": false,
                    "mustEncrypt": false,
                    "historyLength": 0,
                    "sortOrder": 1
                },
                {
                    "secretTemplateFieldId": 11,
                    "name": "Password",
                    "displayName": "Password",
                    "fieldSlugName": "password",
                    "isPassword": true,
                    "isRequired": true,
                    "isFile": false,
                    "isNotes": false,
                    "isUrl": false,
                    "isExpirationField": false,
                    "isIndexable": false,
                    "hideOnView": true,
                    "mustEncrypt": true,
                    "historyLength": 5,
                    "sortOrder": 2
                }
            ]
        }
        "#;

        let t: DelineaTemplate = serde_json::from_str(json).unwrap();

        assert_eq!(t.id, 6001);
        assert_eq!(t.name, "Windows Account");
        assert_eq!(t.password_type_id, Some(2));
        assert_eq!(t.concurrency_id.as_deref(), Some("abc-123"));
        assert_eq!(t.fields.len(), 2);

        assert_eq!(t.fields[0].is_password, Some(false));
        assert_eq!(t.fields[1].is_password, Some(true));
        assert_eq!(t.fields[1].field_slug_name.as_deref(), Some("password"));
    }

    #[test]
    fn deserialize_secret_summary() {
        let json = r#"{
            "id": 101,
            "name": "prod-db-root",
            "folderId": 42,
            "lastPasswordChangeDate": "2025-03-15T12:00:00Z",
            "autoChangeEnabled": true,
            "heartbeatStatus": "Success"
        }"#;
        let s: DelineaSecretSummary = serde_json::from_str(json).unwrap();
        assert_eq!(s.id, 101);
        assert_eq!(s.name, "prod-db-root");
        assert_eq!(s.folder_id, Some(42));
        assert!(s.auto_change_enabled);
        assert_eq!(s.heartbeat_status.as_deref(), Some("Success"));
    }

    #[test]
    fn deserialize_secret_summary_optional_nulls() {
        let json = r#"{
            "id": 202,
            "name": "orphan-secret",
            "folderId": null,
            "lastPasswordChangeDate": null,
            "autoChangeEnabled": false,
            "heartbeatStatus": null
        }"#;
        let s: DelineaSecretSummary = serde_json::from_str(json).unwrap();
        assert!(s.folder_id.is_none());
        assert!(s.last_password_change_date.is_none());
        assert!(s.heartbeat_status.is_none());
    }

    #[test]
    fn deserialize_group() {
        let json = r#"
        {
            "id": 10,
            "name": "Domain Admins",
            "enabled": true,
            "domainId": 1,
            "domainName": "LAB",
            "domainGuid": "abc-123",
            "groupType": "Directory",
            "isPlatform": false,
            "memberCount": 5,
            "synchronized": true,
            "synchronizeNow": false,
            "created": "2026-05-11T10:00:00Z"
        }
        "#;

        let group: DelineaGroup = serde_json::from_str(json).unwrap();

        assert_eq!(group.id, 10);
        assert_eq!(group.name, "Domain Admins");
        assert_eq!(group.enabled, Some(true));
        assert_eq!(group.domain_id, Some(1));
        assert_eq!(group.domain_name.as_deref(), Some("LAB"));
        assert_eq!(group.member_count, Some(5));
    }
    #[test]
    fn deserialize_group_role() {
        let json = r#"
        {
            "roleId": 3,
            "name": "Secret Server Administrator"
        }
        "#;

        let role: DelineaGroupRole = serde_json::from_str(json).unwrap();

        assert_eq!(role.role_id, 3);
        assert_eq!(role.name, "Secret Server Administrator");
    }
}
