from fastapi import FastAPI

from . import api, web


def create_app() -> FastAPI:
    app = FastAPI(title="KYC Light", version="0.2.0")
    app.include_router(api.router)
    app.include_router(web.router)
    return app


app = create_app()
