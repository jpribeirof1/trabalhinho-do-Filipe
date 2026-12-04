import sqlite3
from datetime import datetime

DB_NAME = "taskflow.db"

def get_connection():
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL,
            descricao TEXT,
            prioridade TEXT NOT NULL CHECK(prioridade IN ('Baixa', 'Media', 'Alta')),
            status TEXT NOT NULL DEFAULT 'Pendente' CHECK(status IN ('Pendente', 'Em Andamento', 'Concluida')),
            criado_em TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()
