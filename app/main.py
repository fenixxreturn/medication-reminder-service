"""Фабрика приложения и точка входа ASGI."""

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.routes import router
from app.config import Settings
from app.db.models import Base
from app.i18n import t


def create_app(settings: Settings | None = None) -> FastAPI:
    """Собрать приложение; тесты передают свой ``Settings``."""
    settings = settings or Settings()

    connect_args = (
        {"check_same_thread": False}
        if settings.database_url.startswith("sqlite")
        else {}
    )
    engine = create_engine(settings.database_url, connect_args=connect_args)
    Base.metadata.create_all(engine)

    app = FastAPI(
        title=t("app_title"),
        version="1.0.0",
        description=t("app_description"),
    )
    app.state.settings = settings
    app.state.session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    app.include_router(router)

    @app.exception_handler(RequestValidationError)
    async def _validation_as_400(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        """Отдавать некорректный ввод как 400, а не как дефолтный 422 от FastAPI."""
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": jsonable_encoder(exc.errors())},
        )

    return app


app = create_app()
