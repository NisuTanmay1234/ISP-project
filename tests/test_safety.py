from agents.models import DraftPack

def test_draft_contract_requires_all_sections():
    draft = DraftPack(call_script="Call 1930", ncrp_fields={"amount":"[NOT PROVIDED]"}, bank_letter="Draft")
    assert draft.call_script and draft.bank_letter

def test_no_automatic_filing_or_funds_action_in_tracker():
    import agents.tracker as tracker
    assert not hasattr(tracker, "file_complaint")
    assert not hasattr(tracker, "freeze_funds")
