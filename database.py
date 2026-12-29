import logging
from contextlib import contextmanager
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from fastapi import HTTPException
from psycopg import errors

load_dotenv(Path(__file__).with_name(".env"))
logger = logging.getLogger(__name__)


def get_connection():
    return psycopg.connect(connect_timeout=5)


@contextmanager
def db_cursor():
    try:
        with get_connection() as conn, conn.cursor() as cursor:
            yield cursor
    except (psycopg.OperationalError, errors.InsufficientPrivilege) as exc:
        logger.error("Acesso ao PostgreSQL indisponível (%s)", type(exc).__name__)
        raise HTTPException(503, "Acesso ao PostgreSQL indisponível.") from exc
    except psycopg.Error as exc:
        logger.error("Erro de banco (%s, SQLSTATE %s)", type(exc).__name__, exc.sqlstate)
        raise HTTPException(500, "Erro ao acessar o banco de dados.") from exc
