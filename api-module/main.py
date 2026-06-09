import logging

from pydantic import BaseModel
from config import APP_HOST, MONGO_DB_NAME, JWT_SECRET_KEY
import uvicorn
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm

# Routers principales de la API.
from api.routers.health import router as health_router
from api.routers.dashboard import router as dashboard_router
from api.routers.logs import router as logs_router
from api.routers.alerts import router as alerts_router
from api.routers.auth_endpoints import router as auth_router
from api.routers.whitelist import router as whitelist_router
from api.routers.policies import router as policies_router
from api.routers.retention import router as retention_router
from api.routers.rules import router as rules_router
from api.routers.users import router as users_router
from api.routers.system_events import router as system_events_router
from api.routers.models import router as models_router
from api.routers.blacklist import router as blacklist_router
from api.routers.secrets import router as secrets_router

from config import APP_NAME, CORS_ORIGINS, LOG_LEVEL, APP_HOST, APP_PORT

logging.basicConfig(level=LOG_LEVEL)
logger = logging.getLogger(__name__)

app = FastAPI(title=APP_NAME)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Esquema Bearer que comparten los endpoints protegidos.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")




app.include_router(auth_router)
app.include_router(health_router)
app.include_router(dashboard_router)
app.include_router(logs_router)
app.include_router(alerts_router)
app.include_router(whitelist_router)
app.include_router(policies_router)
app.include_router(retention_router)
app.include_router(rules_router)
app.include_router(users_router)
app.include_router(system_events_router)
app.include_router(models_router)
app.include_router(blacklist_router)
app.include_router(secrets_router)

class RefreshRequest(BaseModel):
    refreshToken: str

@app.get("/")
# Endpoint minimo para comprobar que la API ha arrancado.
def hola():
    return {"mensaje": "API funcionando"}





if __name__ == "__main__":
    uvicorn.run("main:app", host=APP_HOST, port=APP_PORT, reload=True)
