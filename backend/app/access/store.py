"""
Purpose: Persist farmer accounts and their companies. Two interchangeable
         backends behind one interface:
           - Supabase (Postgres) when the link is up;
           - a local JSON file (access/data/accounts.json) as the offline
             emergency store.
         `get_account_store()` returns a resilient wrapper that uses Supabase
         when app.db.connectivity says the link is up and transparently falls
         back to the local file on any network error.
Inputs:  Empresa / Cuenta field values from the service layer.
Outputs: Empresa and Cuenta models.

DB_MODE governs routing: "local" forces the file backend, "supabase" forbids
the fallback (errors surface), "auto" (default) does the graceful failover.
"""
from __future__ import annotations

import json
import logging
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from app.access.models import Cuenta, Empresa
from app.core.config import get_settings
from app.db import connectivity
from app.db.client import get_persistence_client

logger = logging.getLogger("bloomwatch.access.store")

_DATA_DIR = Path(__file__).resolve().parent / "data"
_LOCAL_FILE = _DATA_DIR / "accounts.json"


class EmpresaExists(Exception):
    pass


class EmpresaNotFound(Exception):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _new_id() -> str:
    return str(uuid.uuid4())


# --- local JSON backend ----------------------------------------------

class LocalAccountStore:
    """File-backed store. Safe for a single process; a lock serialises writes."""

    def __init__(self, path: Path | None = None) -> None:
        # Resolve at call time so tests can repoint _LOCAL_FILE before use.
        self._path = path or _LOCAL_FILE
        self._lock = threading.Lock()

    def _read(self) -> dict:
        if not self._path.exists():
            return {"empresas": [], "cuentas": []}
        try:
            return json.loads(self._path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            logger.exception("accounts.json ilegible; empezando vacio")
            return {"empresas": [], "cuentas": []}

    def _write(self, data: dict) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")
        tmp.replace(self._path)

    # empresas
    def list_empresas(self) -> list[Empresa]:
        return [Empresa(**e) for e in self._read()["empresas"]]

    def get_empresa(self, empresa_id: str) -> Empresa | None:
        return next(
            (Empresa(**e) for e in self._read()["empresas"] if e["id"] == empresa_id),
            None,
        )

    def get_empresa_by_nombre(self, nombre: str) -> Empresa | None:
        key = nombre.strip().lower()
        return next(
            (
                Empresa(**e)
                for e in self._read()["empresas"]
                if e["nombre"].strip().lower() == key
            ),
            None,
        )

    def create_empresa(self, nombre: str) -> Empresa:
        with self._lock:
            data = self._read()
            key = nombre.strip().lower()
            if any(e["nombre"].strip().lower() == key for e in data["empresas"]):
                raise EmpresaExists(nombre)
            empresa = Empresa(id=_new_id(), nombre=nombre.strip(), creada_en=_now())
            data["empresas"].append(json.loads(empresa.model_dump_json()))
            self._write(data)
            return empresa

    # cuentas
    def get_cuenta_by_email_hash(self, email_hash: str) -> Cuenta | None:
        return next(
            (
                Cuenta(**c)
                for c in self._read()["cuentas"]
                if c["email_hash"] == email_hash
            ),
            None,
        )

    def get_cuenta(self, cuenta_id: str) -> Cuenta | None:
        return next(
            (Cuenta(**c) for c in self._read()["cuentas"] if c["id"] == cuenta_id),
            None,
        )

    def create_cuenta(self, cuenta: Cuenta) -> Cuenta:
        with self._lock:
            data = self._read()
            if any(c["email_hash"] == cuenta.email_hash for c in data["cuentas"]):
                raise ValueError("email ya registrado")
            if not cuenta.id:
                cuenta = cuenta.model_copy(update={"id": _new_id()})
            data["cuentas"].append(json.loads(cuenta.model_dump_json()))
            self._write(data)
            return cuenta

    def set_verificado(self, cuenta_id: str) -> None:
        with self._lock:
            data = self._read()
            for c in data["cuentas"]:
                if c["id"] == cuenta_id:
                    c["verificado"] = True
            self._write(data)

    def touch_ultimo_acceso(self, cuenta_id: str) -> None:
        with self._lock:
            data = self._read()
            for c in data["cuentas"]:
                if c["id"] == cuenta_id:
                    c["ultimo_acceso"] = _now().isoformat()
            self._write(data)


# --- Supabase backend ----------------------------------------------

class SupabaseAccountStore:
    """Thin mapping onto the `empresa` and `agricultor` tables."""

    def __init__(self, client) -> None:
        self._c = client

    def list_empresas(self) -> list[Empresa]:
        rows = self._c.table("empresa").select("*").order("nombre").execute().data
        return [Empresa(**r) for r in rows]

    def get_empresa(self, empresa_id: str) -> Empresa | None:
        rows = self._c.table("empresa").select("*").eq("id", empresa_id).execute().data
        return Empresa(**rows[0]) if rows else None

    def get_empresa_by_nombre(self, nombre: str) -> Empresa | None:
        rows = (
            self._c.table("empresa").select("*").ilike("nombre", nombre.strip()).execute().data
        )
        return Empresa(**rows[0]) if rows else None

    def create_empresa(self, nombre: str) -> Empresa:
        existing = self.get_empresa_by_nombre(nombre)
        if existing:
            raise EmpresaExists(nombre)
        row = self._c.table("empresa").insert({"nombre": nombre.strip()}).execute().data[0]
        return Empresa(**row)

    def get_cuenta_by_email_hash(self, email_hash: str) -> Cuenta | None:
        rows = (
            self._c.table("agricultor").select("*").eq("email_hash", email_hash).execute().data
        )
        return Cuenta(**rows[0]) if rows else None

    def get_cuenta(self, cuenta_id: str) -> Cuenta | None:
        rows = self._c.table("agricultor").select("*").eq("id", cuenta_id).execute().data
        return Cuenta(**rows[0]) if rows else None

    def create_cuenta(self, cuenta: Cuenta) -> Cuenta:
        payload = json.loads(cuenta.model_dump_json())
        payload.pop("id", None)  # let Postgres generate the uuid
        payload.pop("creada_en", None)
        row = self._c.table("agricultor").insert(payload).execute().data[0]
        return Cuenta(**row)

    def set_verificado(self, cuenta_id: str) -> None:
        self._c.table("agricultor").update({"verificado": True}).eq("id", cuenta_id).execute()

    def touch_ultimo_acceso(self, cuenta_id: str) -> None:
        self._c.table("agricultor").update(
            {"ultimo_acceso": _now().isoformat()}
        ).eq("id", cuenta_id).execute()


# --- resilient router ----------------------------------------------

_READ_METHODS = {
    "list_empresas",
    "get_empresa",
    "get_empresa_by_nombre",
    "get_cuenta_by_email_hash",
    "get_cuenta",
}


class ResilientAccountStore:
    """Prefer Supabase; fall back to the local file on any network failure."""

    def __init__(self) -> None:
        self._local = LocalAccountStore()

    def _supabase(self) -> SupabaseAccountStore | None:
        client = get_persistence_client()
        return SupabaseAccountStore(client) if client is not None else None

    def __getattr__(self, name: str):
        if name.startswith("_"):
            raise AttributeError(name)

        def call(*args, **kwargs):
            mode = (get_settings().DB_MODE or "auto").strip().lower()
            use_supabase = mode != "local" and connectivity.online()
            if use_supabase:
                remote = self._supabase()
                if remote is not None:
                    try:
                        return getattr(remote, name)(*args, **kwargs)
                    except (EmpresaExists, EmpresaNotFound, ValueError):
                        raise
                    except Exception as exc:  # noqa: BLE001 - degrade, don't crash
                        connectivity.note_supabase_failure(str(exc)[:200])
                        if mode == "supabase":
                            raise
                        logger.warning(
                            "Supabase '%s' fallo (%s); usando store local", name, exc
                        )
            return getattr(self._local, name)(*args, **kwargs)

        return call


_store = ResilientAccountStore()


def get_account_store() -> ResilientAccountStore:
    return _store
