from fastapi import FastAPI
from app.routers import semaforos

app = FastAPI(
    title="Semáforos Recife API",
    description="API pública para consulta de semáforos do Recife.",
    version="0.1.0",
)
app.include_router(semaforos.router)


@app.get("/", tags=["Inicial"])
def inicio():
    return {
        "projeto": "Semáforos Recife",
        "mensagem": "API funcionando corretamente!",
        "documentacao": "/docs",
    }


@app.get("/health", tags=["Monitoramento"])
def health_check():
    return {"status": "online"}
