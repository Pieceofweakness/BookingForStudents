from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("booking_db", "0004_add_query_indexes"),
    ]

    operations = [
        migrations.RunSQL(
            sql=[
                """
                CREATE TABLE api_sessions (
                    id UUID PRIMARY KEY,
                    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    refresh_jti UUID NOT NULL UNIQUE,
                    expires_at TIMESTAMPTZ NOT NULL,
                    revoked_at TIMESTAMPTZ,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """,
                "CREATE INDEX idx_api_sessions_user ON api_sessions(user_id)",
                """
                CREATE TABLE api_idempotency (
                    operation VARCHAR(100) NOT NULL,
                    actor_scope VARCHAR(100) NOT NULL,
                    idempotency_key VARCHAR(128) NOT NULL,
                    request_hash CHAR(64) NOT NULL,
                    response_status INTEGER,
                    response_body JSONB,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (operation, actor_scope, idempotency_key),
                    CONSTRAINT chk_api_idempotency_key_length
                        CHECK (length(idempotency_key) >= 8)
                )
                """,
            ],
            reverse_sql=[
                "DROP TABLE IF EXISTS api_idempotency",
                "DROP INDEX IF EXISTS idx_api_sessions_user",
                "DROP TABLE IF EXISTS api_sessions",
            ],
        ),
    ]
