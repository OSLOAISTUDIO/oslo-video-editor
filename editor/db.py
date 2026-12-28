"""Banco local: um arquivo SQLite na pasta de dados do usuário."""
import json
import os
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

DATA = Path(os.environ.get("OSLO_EDITOR_DADOS") or Path.home() / "OSLO-Video-Editor")
JSON = {"data", "transcript", "camera", "brief", "plan"}
SCHEMA = """
create table if not exists brand (id integer primary key check (id = 1), data text not null);
create table if not exists projects (
  id text primary key, title text not null, source text not null, kind text not null check (kind in ('reel', 'long', 'cut')),
  parent_id text references projects on delete cascade, clips int, brief text, transcript text, camera text, created_at text not null
);
create table if not exists versions (
  id text primary key, project_id text not null references projects on delete cascade, n int not null, base_n int, prompt text not null default '',
  status text not null default 'queued' check (status in ('queued', 'transcribing', 'planning', 'rendering', 'ready', 'failed')),
  message text not null default '', plan text, duration real, created_at text not null, unique (project_id, n)
);
"""


def start():
    for d in ("videos", "marca", "prontos"):
        (DATA / d).mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(DATA / "editor.db")) as con:
        con.execute("pragma journal_mode=wal")
        con.executescript(SCHEMA)


def query(sql, *args):
    with closing(sqlite3.connect(DATA / "editor.db", timeout=20)) as con, con:
        con.row_factory = sqlite3.Row
        con.execute("pragma foreign_keys=on")
        rows = [dict(r) for r in con.execute(sql, args)]
    return [{k: json.loads(v) if k in JSON and v else v for k, v in r.items()} for r in rows]


def _set(row):
    return [json.dumps(v) if k in JSON and v is not None else v for k, v in row.items()]


def insert(table, **row):
    row = {"id": str(uuid.uuid4()), "created_at": datetime.now(timezone.utc).isoformat(), **row}
    return query(f"insert into {table} ({','.join(row)}) values ({','.join('?' * len(row))}) returning *", *_set(row))[0]


def update(table, id, **row):
    query(f"update {table} set {','.join(k + '=?' for k in row)} where id=?", *_set(row), id)
