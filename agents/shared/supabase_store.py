"""Supabase REST adapter for Golden Hour Assistant.

All database and Storage requests carry the caller's access token. No service-role
credential is used, so Postgres and Storage RLS remain the authorization boundary.
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any


class SupabaseError(RuntimeError):
    pass


def configured() -> bool:
    return bool(os.getenv("SUPABASE_URL") and os.getenv("SUPABASE_PUBLISHABLE_KEY"))


def _request(path: str, token: str, *, method: str = "GET", body: Any = None,
             headers: dict[str, str] | None = None, raw: bytes | None = None) -> Any:
    if not configured():
        raise SupabaseError("Supabase backend is not configured.")
    base = os.environ["SUPABASE_URL"].rstrip("/")
    key = os.environ["SUPABASE_PUBLISHABLE_KEY"]
    h = {"apikey": key, "Authorization": f"Bearer {token}", "Accept": "application/json"}
    h.update(headers or {})
    data = raw if raw is not None else (json.dumps(body, ensure_ascii=False).encode() if body is not None else None)
    if body is not None:
        h.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(base + path, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            payload = response.read()
            if not payload:
                return None
            ctype = response.headers.get("Content-Type", "")
            return json.loads(payload) if "json" in ctype else payload
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        if exc.code in (401, 403):
            raise SupabaseError("Your sign-in has expired. Please sign in again.") from exc
        raise SupabaseError(f"Supabase request failed ({exc.code}): {detail}") from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise SupabaseError("Supabase could not be reached. Please try again.") from exc


def authenticate(token: str) -> dict:
    if not token or len(token) > 8192:
        raise SupabaseError("Please sign in to continue.")
    user = _request("/auth/v1/user", token)
    if not isinstance(user, dict) or not user.get("id"):
        raise SupabaseError("Please sign in to continue.")
    return user


def _rest(table: str, token: str, query: str = "", *, method: str = "GET",
          body: Any = None, prefer: str | None = None) -> Any:
    headers = {"Prefer": prefer} if prefer else {}
    return _request(f"/rest/v1/{table}{query}", token, method=method, body=body, headers=headers)


def _storage_path(user_id: str, attachment_id: str, kind: str) -> str:
    ext = {"jpeg": "jpg", "png": "png", "webp": "webp", "pdf": "pdf"}[kind]
    return f"{user_id}/{attachment_id}.{ext}"


def upload_evidence(user: dict, token: str, name: str, data: bytes, kind: str) -> dict:
    import secrets
    if len(data) > 5 * 1024 * 1024:
        raise SupabaseError("Files can be up to 5 MB.")
    attachment_id = secrets.token_hex(8)
    path = _storage_path(user["id"], attachment_id, kind)
    mime = {"jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp", "pdf": "application/pdf"}[kind]
    encoded = urllib.parse.quote(path, safe="/")
    _request(f"/storage/v1/object/case-evidence/{encoded}", token, method="POST", raw=data,
             headers={"Content-Type": mime, "x-upsert": "false"})
    return {"id": attachment_id, "name": name[:120], "kind": kind, "size": len(data)}


def evidence_exists(user: dict, token: str, attachment: dict) -> bool:
    path = _storage_path(user["id"], attachment["id"], attachment["kind"])
    encoded = urllib.parse.quote(path, safe="/")
    try:
        _request(f"/storage/v1/object/authenticated/case-evidence/{encoded}", token, method="HEAD")
        return True
    except SupabaseError:
        return False


def save_case(case, user: dict, token: str) -> None:
    from datetime import datetime, timedelta, timezone
    payload = case.model_dump(mode="json")
    record = payload.get("record") or {}
    fields = record.get("amount_inr") or {}
    txn = record.get("txn_datetime") or {}
    bank = record.get("bank") or {}
    utr = record.get("utr") or {}
    payee = record.get("payee_handle") or {}
    try:
        amount = float(re.sub(r"[^0-9.]", "", str(fields.get("value", "")))) if fields.get("value") else None
    except ValueError:
        amount = None
    txn_value = txn.get("value")
    transaction_at = None
    if txn_value:
        try:
            transaction_at = datetime.fromisoformat(txn_value).replace(tzinfo=timezone(timedelta(hours=5, minutes=30))).isoformat()
        except ValueError:
            transaction_at = None
    row = {
        "owner_id": user["id"], "case_code": case.case_id, "case_id": case.case_id,
        "status": case.status, "amount_inr": amount, "transaction_at": transaction_at,
        "bank": bank.get("value"), "utr": utr.get("value"), "payee_handle": payee.get("value"),
        "scam_type": case.triage.scam_type, "payment_method": case.payment_method,
        "ack_number": case.ack_number, "case_data": payload,
        "reported_at": case.reported_at.isoformat() if case.reported_at else None,
        "deadlines": {k: v.isoformat() if hasattr(v, "isoformat") else v for k, v in case.deadlines.items()},
        "bank_reported_on": case.bank_reported_on.isoformat() if case.bank_reported_on else None,
        "bank_reference": case.bank_reference, "victim": case.victim,
        "officer_notes": case.officer_notes, "history": case.history,
    }
    found = _rest("cases", token, f"?case_id=eq.{urllib.parse.quote(case.case_id)}&select=id", prefer="return=representation")
    is_new = not bool(found)
    if found:
        case_uuid = found[0]["id"]
        _rest("cases", token, f"?id=eq.{case_uuid}", method="PATCH", body=row, prefer="return=minimal")
    else:
        created = _rest("cases", token, "?select=id", method="POST", body=row, prefer="return=representation")
        if not created:
            raise SupabaseError("The case could not be saved.")
        case_uuid = created[0]["id"]

    # Idempotently ensure each uploaded object has metadata linked to this case.
    for item in case.attachments:
        path = _storage_path(user["id"], item.id, item.kind)
        encoded_path = urllib.parse.quote(path, safe="")
        existing = _rest("case_attachments", token, f"?storage_path=eq.{encoded_path}&select=id")
        if not existing:
            mime = {"jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp", "pdf": "application/pdf"}[item.kind]
            _rest("case_attachments", token, "", method="POST", body={
                "case_id": case_uuid, "owner_id": user["id"], "storage_path": path,
                "original_name": item.name, "mime_type": mime, "byte_size": item.size,
            }, prefer="return=minimal")
    if is_new:
        _rest("case_events", token, "", method="POST", body={
            "case_id": case_uuid, "owner_id": user["id"], "event_type": "case_created",
            "description": "Case created in Golden Hour Assistant",
        }, prefer="return=minimal")


def load_case(case_id: str, user: dict, token: str):
    from agents.shared.models import CaseFile
    safe_id = urllib.parse.quote(case_id, safe="-")
    rows = _rest("cases", token, f"?case_id=eq.{safe_id}&select=case_data&limit=1")
    if not rows:
        return None
    return CaseFile.model_validate(rows[0]["case_data"])


def delete_case(case_id: str, user: dict, token: str) -> bool:
    safe_id = urllib.parse.quote(case_id, safe="-")
    rows = _rest("cases", token, f"?case_id=eq.{safe_id}&select=id")
    if not rows:
        return False
    case_uuid = rows[0]["id"]
    attachments = _rest("case_attachments", token, f"?case_id=eq.{case_uuid}&select=storage_path")
    for item in attachments or []:
        path = urllib.parse.quote(item["storage_path"], safe="/")
        _request(f"/storage/v1/object/case-evidence/{path}", token, method="DELETE")
    _rest("cases", token, f"?id=eq.{case_uuid}", method="DELETE", prefer="return=minimal")
    return True


def record_study(run, user: dict | None = None, token: str | None = None) -> None:
    """Persist only fixed-label usability metrics; never case text or contact details."""
    import hashlib
    access = token or os.environ["SUPABASE_PUBLISHABLE_KEY"]
    row = {
        "owner_id": user["id"] if user else None,
        "session_hash": hashlib.sha256(run.session.encode("utf-8")).hexdigest(),
        "lang": run.lang, "device": run.device, "proof_kind": run.proof_kind,
        "finished": run.finished, "total_s": run.total_s,
        "ready_to_call_s": run.ready_to_call_s, "step_s": run.step_s,
        "backs": run.backs, "help_opens": run.help_opens, "ease": run.ease,
        "metrics": {},
    }
    _rest("study_runs", access, "", method="POST", body=row, prefer="return=minimal")
