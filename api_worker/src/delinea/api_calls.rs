use std::collections::HashSet;
use std::sync::Arc;

use reqwest::Method;

use crate::delinea::client::DelineaClient;
use crate::delinea::models::{
    DelineaFolder, DelineaFolderPermission, DelineaGroup, DelineaGroupRole,
    DelineaGroupRoleAssignment, DelineaPagedResponse, DelineaTemplate, DelineaUser,
};
use crate::errors::WorkerResult;

const PAGE_SIZE: i64 = 1000;

pub struct SSApiCalls {
    client: Arc<DelineaClient>,
}

impl SSApiCalls {
    /// Crea el wrapper de llamadas usando el cliente compartido
    pub fn new(client: Arc<DelineaClient>) -> Self {
        Self { client }
    }

    /// Devuelve carpetas hijas directas de un parentFolderId usando paginacion
    pub async fn get_subfolders(&self, folder_id: i64) -> WorkerResult<Vec<DelineaFolder>> {
        let mut all_records = Vec::new();
        let mut skip = 0_i64;

        // Delinea pagina con skip/take y se avanza hasta recibir una pagina incompleta
        loop {
            let path =
                format!("/folders?filter.parentFolderId={folder_id}&skip={skip}&take={PAGE_SIZE}");

            let response: DelineaPagedResponse<DelineaFolder> =
                self.client.request(Method::GET, &path, None::<&()>).await?;

            let count = response.records.len();
            all_records.extend(response.records);

            if count < PAGE_SIZE as usize {
                break;
            }

            skip += PAGE_SIZE;
        }

        Ok(all_records)
    }

    /// Busca carpetas raiz
    ///
    /// Primero intenta obtener todas las carpetas visibles sin filtro
    /// Esto evita depender de que la raiz sea 0, -1 o null
    pub async fn get_root_folders(&self) -> WorkerResult<Vec<DelineaFolder>> {
        let mut all_records = Vec::new();
        let mut skip = 0_i64;

        loop {
            let path = format!("/folders?skip={skip}&take={PAGE_SIZE}");

            let response: DelineaPagedResponse<DelineaFolder> =
                self.client.request(Method::GET, &path, None::<&()>).await?;

            let count = response.records.len();

            for folder in response.records {
                if folder.parent_folder_id.is_none() || folder.parent_folder_id == Some(0) {
                    all_records.push(folder);
                }
            }

            if count < PAGE_SIZE as usize {
                break;
            }

            skip += PAGE_SIZE;
        }

        Ok(all_records)
    }

    /// Recorrido completo del arbol de carpetas
    ///
    /// Usa pila iterativa, no recursion real, para evitar desbordamiento de stack
    /// Usa HashSet para evitar ciclos o procesado duplicado
    pub async fn get_folders(&self) -> WorkerResult<Vec<DelineaFolder>> {
        let mut all_folders = Vec::new();
        let mut visited = HashSet::<i64>::new();

        let root_folders = self.get_root_folders().await?;

        let mut pending_folder_ids: Vec<i64> = Vec::new();

        for folder in root_folders {
            if visited.insert(folder.id) {
                pending_folder_ids.push(folder.id);
                all_folders.push(folder);
            }
        }

        while let Some(parent_id) = pending_folder_ids.pop() {
            let children = self.get_subfolders(parent_id).await?;

            for folder in children {
                if visited.insert(folder.id) {
                    pending_folder_ids.push(folder.id);
                    all_folders.push(folder);
                }
            }
        }

        Ok(all_folders)
    }

    /// Permisos asignados directamente a una carpeta
    ///
    /// Equivalente a la consulta manual:
    /// /folder-permissions?filter.folderId={folderId}
    pub async fn get_folder_permissions(
        &self,
        folder_id: i64,
    ) -> WorkerResult<Vec<DelineaFolderPermission>> {
        let mut all_records = Vec::new();
        let mut skip = 0_i64;

        loop {
            let path = format!(
                "/folder-permissions?filter.folderId={folder_id}&skip={skip}&take={PAGE_SIZE}"
            );

            let response: DelineaPagedResponse<DelineaFolderPermission> =
                self.client.request(Method::GET, &path, None::<&()>).await?;

            let count = response.records.len();
            all_records.extend(response.records);

            if count < PAGE_SIZE as usize {
                break;
            }

            skip += PAGE_SIZE;
        }

        Ok(all_records)
    }

    /// Obtiene permisos para todas las carpetas sincronizadas
    pub async fn get_all_folder_permissions(
        &self,
        folders: &[DelineaFolder],
    ) -> WorkerResult<Vec<DelineaFolderPermission>> {
        let mut all_permissions = Vec::new();

        // Los permisos se piden carpeta a carpeta porque el endpoint filtra por folderId
        for folder in folders {
            let mut permissions = self.get_folder_permissions(folder.id).await?;
            all_permissions.append(&mut permissions);
        }

        Ok(all_permissions)
    }

    /// Obtiene usuarios activos e inactivos desde Delinea
    pub async fn get_users(&self) -> WorkerResult<Vec<DelineaUser>> {
        let mut all_records = Vec::new();
        let mut skip = 0_i64;

        loop {
            let path = format!("/users?filter.includeInactive=true&skip={skip}&take={PAGE_SIZE}");

            let response: DelineaPagedResponse<DelineaUser> =
                self.client.request(Method::GET, &path, None::<&()>).await?;

            let count = response.records.len();
            all_records.extend(response.records);

            if count < PAGE_SIZE as usize {
                break;
            }

            skip += PAGE_SIZE;
        }

        Ok(all_records)
    }

    /// Obtiene plantillas de secretos disponibles en Delinea
    pub async fn get_templates(&self) -> WorkerResult<Vec<DelineaTemplate>> {
        let mut all_records = Vec::new();
        let mut skip = 0_i64;

        loop {
            let path = format!(
                "/secret-templates?filter.includeInactive=true&filter.includeSecretCount=false&skip={skip}&take={PAGE_SIZE}"
            );

            let response: DelineaPagedResponse<DelineaTemplate> =
                self.client.request(Method::GET, &path, None::<&()>).await?;

            let count = response.records.len();
            all_records.extend(response.records);

            if count < PAGE_SIZE as usize {
                break;
            }

            skip += PAGE_SIZE;
        }

        Ok(all_records)
    }

    /// Devuelve el JSON completo de un secreto concreto
    pub async fn get_secret_by_id(&self, secret_id: i64) -> WorkerResult<serde_json::Value> {
        let path = format!("/secrets/{secret_id}?includeInactive=true");

        self.client.request(Method::GET, &path, None::<&()>).await
    }

    /// Lista los secretos directos de una carpeta sin bajar a subcarpetas
    pub async fn get_secrets_by_folder(
        &self,
        folder_id: i64,
    ) -> WorkerResult<Vec<crate::delinea::models::DelineaSecretSummary>> {
        let path = format!(
            "/secrets?filter.folderId={folder_id}&filter.includeSubFolders=false&skip=0&take=1000"
        );

        let response: DelineaPagedResponse<crate::delinea::models::DelineaSecretSummary> =
            self.client.request(Method::GET, &path, None::<&()>).await?;

        Ok(response.records)
    }

    /// Obtiene grupos activos e inactivos desde Delinea
    pub async fn get_groups(&self) -> WorkerResult<Vec<DelineaGroup>> {
        let mut all_records = Vec::new();
        let mut skip = 0_i64;

        loop {
            let path = format!("/groups?filter.includeInactive=true&skip={skip}&take={PAGE_SIZE}");

            let response: DelineaPagedResponse<DelineaGroup> =
                self.client.request(Method::GET, &path, None::<&()>).await?;

            let count = response.records.len();
            all_records.extend(response.records);

            if count < PAGE_SIZE as usize {
                break;
            }

            skip += PAGE_SIZE;
        }

        Ok(all_records)
    }

    /// Obtiene los roles asignados a un grupo
    pub async fn get_group_roles(&self, group_id: i64) -> WorkerResult<Vec<DelineaGroupRole>> {
        let mut all_records = Vec::new();
        let mut skip = 0_i64;

        loop {
            let path = format!("/groups/{group_id}/roles?skip={skip}&take={PAGE_SIZE}");

            let response: DelineaPagedResponse<DelineaGroupRole> =
                self.client.request(Method::GET, &path, None::<&()>).await?;

            let count = response.records.len();
            all_records.extend(response.records);

            if count < PAGE_SIZE as usize {
                break;
            }

            skip += PAGE_SIZE;
        }

        Ok(all_records)
    }

    /// Normaliza todas las asignaciones grupo-rol para guardarlas en cache
    pub async fn get_all_group_roles(
        &self,
        groups: &[DelineaGroup],
    ) -> WorkerResult<Vec<DelineaGroupRoleAssignment>> {
        let mut all_assignments = Vec::new();

        // Se normaliza la relacion grupo-rol para cachearla como entidad propia
        for group in groups {
            let roles = self.get_group_roles(group.id).await?;

            for role in roles {
                all_assignments.push(DelineaGroupRoleAssignment {
                    group_id: group.id,
                    role_id: role.role_id,
                    role_name: role.name,
                });
            }
        }

        Ok(all_assignments)
    }
}
