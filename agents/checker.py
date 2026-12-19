from agents.models import DraftPack, CheckResult
import json, os

def check_drafts(drafts: DraftPack, known_facts: dict) -> CheckResult:
    if os.getenv("AI_PROVIDER", "mock").lower() != "anthropic":
        from agents.demo import check_demo_drafts
        return check_demo_drafts(drafts, known_facts)
    from anthropic import Anthropic
    client = Anthropic()
    system = """Independent factuality and safety checker. Flag invented amounts/UTRs/dates, OTP/PIN/password/CVV/fee requests, recovery guarantees, claims of filed complaints or frozen funds. Return JSON {passed:boolean,problems:[string]}."""
    response = client.messages.create(model=os.getenv("ANTHROPIC_MODEL","claude-sonnet-4-5-20250929"), max_tokens=800, system=system, messages=[{"role":"user","content":json.dumps({"drafts":drafts.model_dump(),"known_facts":known_facts},default=str)}])
    from agents.extractor import _parse_json
    raw = "".join(b.text for b in response.content if getattr(b,"type","")=="text")
    result = _parse_json(raw)
    text = json.dumps(drafts.model_dump()).lower()
    hard = [term for term in ("share your otp","share your pin","send your password","pay a recovery fee","guaranteed recovery") if term in text]
    problems = list(dict.fromkeys(result.get("problems",[]) + (["Unsafe instruction detected: "+", ".join(hard)] if hard else [])))
    return CheckResult(passed=bool(result.get("passed",False)) and not problems, problems=problems)
