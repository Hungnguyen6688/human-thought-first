"""State machine for explicitly classified and confirmed interview events."""
import re
from dataclasses import dataclass, field
from router import readiness

@dataclass
class Interview:
    source_required: bool = True
    source_available: bool = False
    personal: bool = True
    evidence_required: bool = True
    view: str = ""
    reasons: list = field(default_factory=list)
    emotions: list = field(default_factory=list)
    counterarguments: list = field(default_factory=list)
    associations: list = field(default_factory=list)
    missing_evidence: set = field(default_factory=set)
    evidence: list = field(default_factory=list)
    questions: dict = field(default_factory=dict)
    answers: dict = field(default_factory=dict)
    rejected: list = field(default_factory=list)
    history: list = field(default_factory=list)
    draft_revision: str = ""
    reviewed_revision: str = ""
    declined: bool = False

    @property
    def state(self):
        if self.declined and self.personal:
            return "NEUTRAL_ONLY"
        if self.draft_revision:
            return "FINAL_READY" if self.reviewed_revision == self.draft_revision else "REVIEW_REQUIRED"
        return readiness(self.source_required, self.source_available, self.personal,
                         bool(self.view), bool(self.reasons),
                         not self.missing_evidence and (not self.evidence_required or bool(self.evidence)))

    def ask(self, questions):
        if self.state in {"DRAFT_READY", "FINAL_READY", "REVIEW_REQUIRED", "NEUTRAL_ONLY"}:
            raise ValueError("Interview must stop")
        if not 1 <= len(questions) <= 2:
            raise ValueError("Ask one or two questions")
        normalized = [" ".join(re.sub(r"[^\w\s]", "", q.casefold()).split()) for q in questions]
        if not all(normalized) or len(set(normalized)) != len(normalized) or any(q in self.questions for q in normalized):
            raise ValueError("Duplicate or empty question")
        self.questions.update(zip(normalized, questions))
        return normalized

    def confirm(self, kind, text, question_id=None):
        if not text.strip():
            raise ValueError("Empty confirmation")
        if question_id is not None:
            if question_id not in self.questions:
                raise ValueError("Unknown question")
            self.answers[question_id] = text
        if kind == "view":
            if self.view and self.view != text:
                self.history.append(self.view)
                self.reasons.clear()
                self.associations.clear()
                self.emotions.clear()
                self.counterarguments.clear()
                self.evidence.clear()
            self.view = text
        elif kind in {"reasons", "emotions", "counterarguments", "associations", "evidence", "rejected"}:
            if kind == "rejected" and text in self.associations:
                self.associations.remove(text)
            if kind == "associations" and text in self.rejected:
                self.rejected.remove(text)
            getattr(self, kind).append(text)
        elif kind == "missing":
            self.missing_evidence.add(text)
        elif kind == "resolved":
            self.missing_evidence.discard(text)
        else:
            raise ValueError("Unknown event")
        self.draft_revision = self.reviewed_revision = ""

    def draft(self, revision):
        if self.state != "DRAFT_READY":
            raise ValueError("Not ready")
        if not revision:
            raise ValueError("Missing revision")
        self.draft_revision = revision

    def review(self, revision, gate):
        if not self.draft_revision or revision != self.draft_revision or gate.get("status") != "FINAL_READY":
            raise ValueError("Review not current or incomplete")
        self.reviewed_revision = revision
