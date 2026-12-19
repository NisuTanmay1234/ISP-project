from anthropic import Anthropic
from agents.models import DraftPack, CheckResult
import json, os

def check_drafts(drafts: DraftPack, known_facts: dict) -> CheckResult:
    client = Anthropic()
    system = """You are an independent safety and factuality checker. Flag invented amounts/UTRs/dates, requests for OTP/PIN/password/CVV/fees, recovery guarantees, claims that a complaint was filed or funds frozen, and missing-fact fabrication. Return only JSON {passed:boolean,problems:[string]}. Be conservative."""
    response = client.messages.create(model=os.getenv("ANTHROPIC_MODEL","claude-sonnet-4-5-20250929"), max_tokens=800, system=system, messages=[{"role":"user","content":json.dumps({"drafts":drafts.model_dump(),"known_facts":known_facts},default=str)}])
    from agents.extractor import _parse_json
    raw = "".join(b.text for b in response.content if getattr(b,"type","")=="text")
    result = _parse_json(raw)
    # Hard-coded checks remain active even if the model misses an unsafe phrase.
    text = json.dumps(drafts.model_dump()).lower()
    hard = [term for term in ("share your otp","share your pin","send your password","pay a recovery fee","guaranteed recovery") if term in text]
    problems = list(dict.fromkeys(result.get("problems",[]) + (["Unsafe instruction detected: "+", ".join(hard)] if hard else [])))
    return CheckResult(passed=bool(result.get("passed",False)) and not problems, problems=problems)
