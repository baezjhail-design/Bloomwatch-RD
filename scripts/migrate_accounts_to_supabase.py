"""
Purpose: One-way sync of the offline account store into Supabase. The local
         JSON store (backend/app/access/data/accounts.json) fills up whenever the
         backend runs without a working Supabase link; this script pushes those
         `empresa` and `agricultor` rows into Postgres and then empties the local
         file so Supabase is the single source of truth from that point on.
         Idempotent and safe to re-run (e.g. once per machine that has a local
         store): existing empresas are matched by lowercased name, existing
         agricultores by email_hash, and matches are skipped, not duplicated.
Inputs:  - backend/app/access/data/accounts.json (the local store);
         - Supabase credentials from app.core.config settings (needs the
           service_role key -- an anon key is blocked by RLS and the script
           aborts with that message).
         CLI flags:
           --dry-run   report what would be inserted, write nothing;
           --keep-local  migrate but do NOT empty the local file afterwards.
Outputs: rows inserted into public.empresa / public.agricultor; the local file
         rewritten to an empty store (unless --keep-local); a printed summary
         (inserted / skipped per table). Exit 0 on success, 1 on any failure.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from app.db import connectivity  # noqa: E402
from app.db.client import get_persistence_client  # noqa: E402

_LOCAL_FILE = (
    _BACKEND_DIR / "app" / "access" / "data" / "accounts.json"
)
_EMPTY_STORE = {"empresas": [], "cuentas": []}

_AGRICULTOR_COLUMNS = (
    "id",
    "nombre",
    "email_hash",
    "email_cifrado",
    "telefono_cifrado",
    "password_hash",
    "rol",
    "empresa_id",
    "verificado",
    "creada_en",
    "ultimo_acceso",
)


def _load_local() -> dict:
    if not _LOCAL_FILE.exists():
        return dict(_EMPTY_STORE)
    data = json.loads(_LOCAL_FILE.read_text(encoding="utf-8"))
    data.setdefault("empresas", [])
    data.setdefault("cuentas", [])
    return data


def _require_writable_supabase():
    client = get_persistence_client()
    if client is None:
        _abort("Supabase no está configurado (falta SUPABASE_URL o la key).")
    if not connectivity.key_can_write():
        _abort(
            "La key efectiva de Supabase no es service_role: RLS bloquea la "
            "escritura. Poné la service_role key en SUPABASE_SERVICE_KEY."
        )
    if not connectivity.online():
        _abort(f"Supabase no está accesible ahora: {connectivity.status()['reason']}")
    return client


def _abort(msg: str) -> None:
    print(f"\n  x  {msg}\n", flush=True)
    raise SystemExit(1)


def migrate(*, dry_run: bool = False, keep_local: bool = False) -> dict:
    local = _load_local()
    client = _require_writable_supabase()

    # --- empresas -----------------------------------------------------
    remote_empresas = client.table("empresa").select("id,nombre").execute().data
    by_name = {e["nombre"].strip().lower(): e["id"] for e in remote_empresas}

    id_map: dict[str, str] = {}  # local empresa id -> effective Supabase id
    empresas_inserted = 0
    empresas_skipped = 0
    for e in local["empresas"]:
        key = e["nombre"].strip().lower()
        if key in by_name:
            id_map[e["id"]] = by_name[key]
            empresas_skipped += 1
            continue
        row = {"id": e["id"], "nombre": e["nombre"], "creada_en": e["creada_en"]}
        if not dry_run:
            client.table("empresa").insert(row).execute()
        id_map[e["id"]] = e["id"]
        by_name[key] = e["id"]
        empresas_inserted += 1

    # --- cuentas ----------------------------------------------------
    remote_hashes = {
        r["email_hash"]
        for r in client.table("agricultor").select("email_hash").execute().data
    }
    cuentas_inserted = 0
    cuentas_skipped = 0
    orphaned: list[str] = []
    for c in local["cuentas"]:
        if c["email_hash"] in remote_hashes:
            cuentas_skipped += 1
            continue
        empresa_id = id_map.get(c["empresa_id"])
        if empresa_id is None:
            orphaned.append(c.get("nombre", c["id"]))
            continue
        row = {col: c.get(col) for col in _AGRICULTOR_COLUMNS}
        row["empresa_id"] = empresa_id
        if not dry_run:
            client.table("agricultor").insert(row).execute()
        remote_hashes.add(c["email_hash"])
        cuentas_inserted += 1

    if orphaned:
        _abort(
            "Cuentas sin empresa resoluble (no migradas): "
            + ", ".join(orphaned)
            + ". Revisá el accounts.json."
        )

    emptied = False
    if not dry_run and not keep_local:
        _LOCAL_FILE.write_text(
            json.dumps(_EMPTY_STORE, indent=2) + "\n", encoding="utf-8"
        )
        emptied = True

    return {
        "dry_run": dry_run,
        "empresas_inserted": empresas_inserted,
        "empresas_skipped": empresas_skipped,
        "cuentas_inserted": cuentas_inserted,
        "cuentas_skipped": cuentas_skipped,
        "local_emptied": emptied,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--keep-local", action="store_true")
    args = parser.parse_args(argv)

    summary = migrate(dry_run=args.dry_run, keep_local=args.keep_local)

    print()
    print("  Migración de cuentas locales -> Supabase")
    print("  " + "=" * 44)
    tag = "  (dry-run, no se escribió nada)" if summary["dry_run"] else ""
    print(f"  empresas   : +{summary['empresas_inserted']} nuevas, "
          f"{summary['empresas_skipped']} ya estaban{tag}")
    print(f"  cuentas    : +{summary['cuentas_inserted']} nuevas, "
          f"{summary['cuentas_skipped']} ya estaban{tag}")
    if summary["local_emptied"]:
        print("  local      : accounts.json vaciado (Supabase es la base ahora)")
    elif not summary["dry_run"]:
        print("  local      : accounts.json intacto (--keep-local)")
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
