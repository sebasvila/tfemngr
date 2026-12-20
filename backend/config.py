"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings.

    Environment variables use the ``TFEM_`` prefix. The development secret in
    ``.env.example`` is a placeholder and must be replaced outside local
    development.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="TFEM_",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "OficinaTFE"
    public_base_url: str = "http://localhost:8080"
    environment: Literal["development", "test", "staging", "production"] = "development"
    log_level: str = "INFO"
    timezone: str = "Europe/Andorra"
    database_url: str = "sqlite:///./data/tfemngr.db"
    runtime_dir: str = "/tmp/tfemngr"
    files_root: str = "./data/files"
    backup_root: str = "./backups"
    backup_retention: int = Field(default=7, ge=1, le=365)
    backup_interval_seconds: int = Field(default=86_400, ge=300, le=604_800)
    web_origins: str = (
        "http://localhost:5173,http://localhost:8080,https://localhost:8443,"
        "http://127.0.0.1:5173,http://127.0.0.1:8080,https://127.0.0.1:8443"
    )
    secret_key: SecretStr = SecretStr("dev-only-change-me")

    session_cookie_name: str = "tfemngr_session"
    csrf_cookie_name: str = "tfemngr_csrf"
    csrf_header_name: str = "X-CSRF-Token"
    cookie_secure: bool | None = None
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    session_ttl_minutes: int = Field(default=720, ge=5, le=43_200)
    session_idle_minutes: int = Field(default=120, ge=5, le=43_200)
    session_touch_seconds: int = Field(default=300, ge=0, le=3_600)
    session_retention_days: int = Field(default=30, ge=1, le=3_650)
    token_retention_days: int = Field(default=30, ge=1, le=3_650)

    password_min_length: int = Field(default=12, ge=12, le=128)
    password_max_length: int = Field(default=128, ge=32, le=1024)
    login_rate_limit_attempts: int = Field(default=10, ge=1, le=1_000)
    login_rate_limit_window_seconds: int = Field(default=60, ge=1, le=86_400)
    login_max_failures: int = Field(default=5, ge=1, le=100)
    account_lockout_minutes: int = Field(default=15, ge=1, le=1_440)
    activation_token_minutes: int = Field(default=1_440, ge=5, le=43_200)
    password_reset_token_minutes: int = Field(default=60, ge=5, le=43_200)
    student_access_grace_days: int = Field(default=180, ge=0, le=3_650)

    email_transport: Literal["mailpit", "google"] = "mailpit"
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    smtp_from: str = "tfemngr@example.test"
    smtp_username: str | None = None
    smtp_password: SecretStr | None = None
    smtp_security: Literal["none", "starttls", "ssl"] = "none"
    smtp_timeout_seconds: int = Field(default=10, ge=1, le=120)

    outbox_poll_interval_seconds: int = Field(default=2, ge=1, le=300)
    worker_maintenance_interval_seconds: int = Field(default=300, ge=60, le=86_400)
    outbox_batch_size: int = Field(default=20, ge=1, le=200)
    outbox_max_attempts: int = Field(default=6, ge=1, le=20)
    outbox_retry_base_seconds: int = Field(default=30, ge=1, le=86_400)
    outbox_retry_max_seconds: int = Field(default=900, ge=1, le=86_400)
    outbox_claim_lease_seconds: int = Field(default=120, ge=10, le=3_600)
    deadline_batch_size: int = Field(default=100, ge=1, le=1000)

    submission_manuscript_max_bytes: int = Field(default=250_000_000, ge=1)
    submission_auxiliary_max_bytes: int = Field(default=1_000_000_000, ge=1)
    submission_manuscript_budget_bytes: int = Field(default=40_000_000_000, ge=1)
    submission_auxiliary_budget_bytes: int = Field(default=60_000_000_000, ge=1)
    submission_capacity_warning_percent: int = Field(default=80, ge=1, le=100)
    submission_temp_ttl_minutes: int = Field(default=1440, ge=1, le=10_080)
    submission_orphan_grace_minutes: int = Field(default=1440, ge=1, le=10_080)
    submission_cleanup_batch_size: int = Field(default=100, ge=1, le=1000)
    submission_inspection_provider: Literal["none"] = "none"
    reminder_student_first_lead_days: int = Field(default=7, ge=1)
    reminder_student_second_lead_days: int = Field(default=2, ge=1)
    reminder_approver_wait_days: int = Field(default=5, ge=1)
    reminder_approver_lead_days: int = Field(default=2, ge=1)
    reminder_batch_size: int = Field(default=100, ge=1, le=1000)

    @model_validator(mode="after")
    def _validate_security_settings(self) -> "Settings":
        if self.environment in {"staging", "production"}:
            secret = self.secret_key.get_secret_value()
            if secret == "dev-only-change-me" or len(secret) < 32:
                raise ValueError(
                    "TFEM_SECRET_KEY must be a unique value of at least 32 characters "
                    "outside development and tests."
                )
        if self.cookie_samesite == "none" and not self.secure_cookies:
            raise ValueError("SameSite=None cookies require secure cookies.")
        if self.session_idle_minutes > self.session_ttl_minutes:
            raise ValueError("Session idle timeout cannot exceed the absolute session lifetime.")
        if self.password_min_length > self.password_max_length:
            raise ValueError("Password minimum length cannot exceed the maximum length.")
        if self.outbox_retry_base_seconds > self.outbox_retry_max_seconds:
            raise ValueError("Outbox retry base delay cannot exceed the maximum delay.")
        if self.submission_manuscript_max_bytes > self.submission_manuscript_budget_bytes:
            raise ValueError("The manuscript per-file limit cannot exceed the manuscript budget.")
        if self.submission_auxiliary_max_bytes > self.submission_auxiliary_budget_bytes:
            raise ValueError("The auxiliary per-file limit cannot exceed the auxiliary budget.")
        if self.reminder_student_second_lead_days >= self.reminder_student_first_lead_days:
            raise ValueError(
                "The second student reminder lead must be shorter than the first lead."
            )
        if self.environment in {"staging", "production"} and self.email_transport == "mailpit":
            raise ValueError(
                "TFEM_EMAIL_TRANSPORT=mailpit is only allowed in development and tests."
            )
        if self.email_transport == "google":
            if not self.smtp_username or self.smtp_password is None:
                raise ValueError(
                    "TFEM_SMTP_USERNAME and TFEM_SMTP_PASSWORD are required "
                    "when TFEM_EMAIL_TRANSPORT=google."
                )
            if self.smtp_security == "none":
                raise ValueError(
                    "TFEM_SMTP_SECURITY must be starttls or ssl when TFEM_EMAIL_TRANSPORT=google."
                )
        return self

    @property
    def cors_origins(self) -> list[str]:
        """Return configured browser origins as a clean list."""

        return [origin.strip() for origin in self.web_origins.split(",") if origin.strip()]

    @property
    def secure_cookies(self) -> bool:
        """Return whether browser cookies must carry the Secure attribute."""

        if self.cookie_secure is not None:
            return self.cookie_secure
        return self.environment in {"staging", "production"}


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings instance."""

    return Settings()


settings = get_settings()
