from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime
import database

app = FastAPI(title="TaskFlow SDD API", version="1.0.0")

@app.on_event("startup")
def startup():
    database.init_db()

# --- Modelos de Especificação (Contratos SDD) ---
class TaskCreate(BaseModel):
    titulo: str = Field(..., min_length=3, max_length=100)
    descricao: Optional[str] = Field(default="", max_length=300)
    prioridade: Literal["Baixa", "Media", "Alta"] = "Media"

class TaskUpdateStatus(BaseModel):
    status: Literal["Pendente", "Em Andamento", "Concluida"]

# --- Endpoints da API REST ---
@app.get("/api/tasks")
def listar_tarefas(status: Optional[str] = None):
    conn = database.get_connection()
    if status and status != "Todas":
        rows = conn.execute("SELECT * FROM tasks WHERE status = ? ORDER BY id DESC", (status,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM tasks ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]

@app.post("/api/tasks", status_code=201)
def criar_tarefa(task: TaskCreate):
    conn = database.get_connection()
    criado_em = datetime.now().strftime("%d/%m/%Y %H:%M")
    cursor = conn.execute(
        "INSERT INTO tasks (titulo, descricao, prioridade, status, criado_em) VALUES (?, ?, ?, 'Pendente', ?)",
        (task.titulo.strip(), task.descricao.strip(), task.prioridade, criado_em)
    )
    conn.commit()
    new_id = cursor.lastrowid
    row = conn.execute("SELECT * FROM tasks WHERE id = ?", (new_id,)).fetchone()
    conn.close()
    return dict(row)

@app.patch("/api/tasks/{task_id}/status")
def atualizar_status(task_id: int, payload: TaskUpdateStatus):
    conn = database.get_connection()
    existing = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")
    conn.execute("UPDATE tasks SET status = ? WHERE id = ?", (payload.status, task_id))
    conn.commit()
    row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    conn.close()
    return dict(row)

@app.delete("/api/tasks/{task_id}", status_code=204)
def deletar_tarefa(task_id: int):
    conn = database.get_connection()
    existing = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")
    conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    conn.commit()
    conn.close()
    return None

@app.get("/api/metrics")
def obter_metricas():
    conn = database.get_connection()
    total = conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
    concluidas = conn.execute("SELECT COUNT(*) FROM tasks WHERE status = 'Concluida'").fetchone()[0]
    pendentes = conn.execute("SELECT COUNT(*) FROM tasks WHERE status != 'Concluida'").fetchone()[0]
    conn.close()
    progresso = round((concluidas / total) * 100, 1) if total > 0 else 0.0
    return {"total": total, "concluidas": concluidas, "pendentes": pendentes, "progresso": progresso}

# --- Camada de Apresentação (Frontend Integrado) ---
@app.get("/", response_class=HTMLResponse)
def index():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()
