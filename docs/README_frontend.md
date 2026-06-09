# Modulo `frontend`

Aplicacion web React/Vite usada para visualizar dashboard, logs, alertas, reglas, configuracion, estado del sistema y gestion de sesion.

## Papel dentro del sistema

El frontend consume la API de `api-module`. Usa tokens JWT guardados en `localStorage`, refresco de sesion y rutas protegidas para mostrar las pantallas de auditoria.

## Archivos y carpetas

- `package.json` y `package-lock.json`: dependencias y scripts npm.
- `vite.config.js`: configuracion de Vite y `base` para GitHub Pages.
- `eslint.config.js`: reglas de lint.
- `index.html`: HTML base de Vite.
- `Dockerfile.dev`: imagen de desarrollo con HMR.
- `Dockerfile.ghpages`: build estatico y servido con nginx.
- `public/`: assets publicos, iconos y favicons.
- `src/main.jsx`: punto de montaje React.
- `src/App.jsx`: rutas publicas y protegidas.
- `src/index.css` y `src/App.css`: estilos globales.
- `src/assets/`: iconos e imagenes usadas desde el codigo.
- `src/components/`: vistas, layout, widgets y clientes de API.

## Componentes principales

- `Home.jsx`: pantalla autenticada principal y coordinacion de tabs.
- `Dashboard.jsx`: metricas, graficas, actividad reciente y alertas.
- `LogExplorer.jsx`: busqueda, filtros, detalle y exportacion de logs.
- `Anomalies.jsx`: gestion de alertas/anomalias.
- `Rules.jsx`: gestion de reglas dinamicas.
- `Settings.jsx`: administradores, whitelist, blacklist y retencion.
- `ModelsHardware.jsx`: estado de servicios, modelo y eventos del sistema.
- `Login.jsx`: autenticacion y flujo 2FA.
- `layout/`: barra lateral, navbar, footer, perfil y panel de alertas.
- `common/`: tabla reutilizable, boton, rutas protegidas y modal 2FA.
- `services/api/`: helpers tipados para llamar a la API y gestionar tokens.

## Configuracion relevante

El frontend usa variables Vite:

- `VITE_API_URL`: URL base del backend. Si no existe, algunos helpers usan `http://localhost:8080`.
- `VITE_BASE_URL`: base de despliegue para builds estaticos; en GitHub Pages se usa `/TFG-Auditoria/`.

## Ejecucion

Desde `frontend`:

```bash
npm install
npm run dev
```

Por defecto Vite sirve en `http://localhost:5173`.

Con Docker y el perfil de desarrollo desde la raiz:

```bash
docker compose --profile dev up --build frontend-dev
```

## Build y previsualizacion

```bash
npm run build
npm run preview
```

## Pruebas

No hay framework de tests unitarios configurado en `package.json`. Las comprobaciones disponibles son:

```bash
npm run lint
npm run build
```

`npm run lint` valida reglas ESLint y `npm run build` comprueba que la aplicacion compila para produccion.
