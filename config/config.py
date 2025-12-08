from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # mongo
    # mongo connection
    DB_DATA_LAKE: str = (
        ""
    )
    MONGO_DB: str = "crawlerDL"

    # selenium crawler infor
    SELENIUM_TYPE: str = "LOCAL"  # "GRID" | "LOCAL"
    SELENIUM_GRID_URL: str = "https://selenium-grid.chanchuachin.online/wd/hub"

    # default crawler infor
    LIMIT: bool | int = (
        False  # giới hạn số lượng url crawl, đặt False để không giới hạn
    )

    class Config:
        env_file = ".env", "/configMaps/tmt-env/.env"
        env_file_encoding = "utf-8"


settings = Settings()
