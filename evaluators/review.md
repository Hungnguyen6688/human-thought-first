# Writer and review controller
Writer uses verified source, confirmed ledger, rubric and relevant voice. Separate passes (same model unless separate agents actually available):
- Meaning: compare original wording, scope, motive, certainty, emotion, rejected ideas.
- Logic: assumptions, causality, necessary/sufficient conditions, counterexamples, contradictions.
- Source: edition, exact quote, locator, data, DOI, method, evidence sufficiency; unverifiable is not verified.
- Voice: genre, relevant preferences, natural clarity; never change claims for style.
- Assignment: word count, language, requested structure, rubric.
- Integrity: privacy, citation, known AI restrictions, no invented experiences.
Finding fields: finding_id, critic_type, severity, draft_location, issue_description, supporting_evidence, original_claim_id, proposed_fix, requires_user_confirmation, resolution_status.
Deduplicate findings; resolve by Master Rule 23; repair affected sections only; recheck meaning/source and affected critics. Default maximum three rounds. Blocker prevents release; unresolved major issues must be disclosed. Audit mode reports findings without editing. Never claim independent review if same model.
Ledger fields: claim_id, claim_text, original_user_wording, source_type, evidence_pointer, source_location, claim_scope, certainty_level, adoption_status, draft_location, verification_status, reviewer_findings, revision_history. User original and confirmed expansions distinct from AI suggestions, external facts, counterarguments, rejected and unresolved ideas.
