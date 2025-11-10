from __future__ import annotations

import difflib
import re
from dataclasses import dataclass
from typing import Dict, Iterable, Optional


@dataclass
class Resolution:
    intent: Optional[str]
    table: Optional[str]
    field: Optional[str]
    person: Optional[str]


class IntentResolver:
    """Lightweight semantic resolver for natural language staff queries."""

    _TABLE_KEYWORDS: Dict[str, set[str]] = {
        "staffs": {
            "staff",
            "employee",
            "employees",
            "doctor",
            "nurse",
            "team",
            "person",
            "people",
            "worker",
            "colleague",
        },
        "lab_results": {
            "lab",
            "labs",
            "test",
            "tests",
            "investigation",
            "report",
            "results",
        },
        "labbilling": {
            "billing",
            "bill",
            "invoice",
            "payment",
            "paid",
            "charges",
            "fee",
            "fees",
        },
    }

    _FIELD_SYNONYMS: Dict[str, set[str]] = {
        "email": {
            "email",
            "mail",
            "email address",
            "contact email",
            "e-mail",
        },
        "phone": {
            "phone",
            "phone number",
            "contact number",
            "mobile",
            "mobile number",
            "call",
        },
        "qualification": {
            "qualification",
            "qualifications",
            "education",
            "degree",
            "course",
            "certification",
        },
        "work_exp": {
            "experience",
            "years of experience",
            "yrs of experience",
            "tenure",
            "how long",
            "worked for",
            "experience does",
            "exp",
        },
        "employee_id": {
            "employee id",
            "emp id",
            "employee number",
            "id number",
            "emp number",
            "emp",
        },
        "department_id": {
            "department",
            "dept",
            "department name",
            "division",
        },
        "role_id": {
            "role",
            "position",
            "job title",
            "title",
            "designation",
        },
        "designation_id": {
            "designation",
            "designation name",
            "job designation",
        },
        "employee_type": {
            "employee type",
            "employment type",
            "type of employee",
            "full time",
            "part time",
        },
        "doctor_fee": {
            "doctor fee",
            "consultation fee",
            "fees",
            "charge",
        },
        "doctor_registration_no": {
            "doctor registration",
            "registration number",
            "registration no",
            "doctor registration number",
        },
        "date_of_joining": {
            "date of joining",
            "joining date",
            "when joined",
            "start date",
        },
        "date_of_birth": {
            "date of birth",
            "birthday",
            "birth date",
            "dob",
        },
        "blood_group": {
            "blood group",
            "blood type",
        },
    }

    _LIST_KEYWORDS = {
        "staffs": {"list", "show", "display", "all", "everyone"},
    }

    _COUNT_KEYWORDS = {
        "staffs": {"count", "how many", "number of", "total"},
    }

    _STOPWORDS = {
        "the",
        "a",
        "an",
        "what",
        "is",
        "of",
        "for",
        "about",
        "tell",
        "me",
        "give",
        "show",
        "list",
        "please",
        "kindly",
        "details",
        "information",
        "know",
        "want",
        "need",
        "to",
        "and",
        "in",
    }

    def resolve(self, question: str, name_lookup: Optional[Dict[str, str]] = None) -> Resolution:
        normalized = question.lower()
        tokens = self._tokenize(normalized)

        table = self._guess_table(normalized, tokens)
        field = self._guess_field(normalized, tokens)

        if not table and field:
            table = "staffs"

        person = self._guess_person(normalized, name_lookup)

        intent: Optional[str] = None
        if table == "staffs" and field:
            intent = "staff_attribute"
        elif table == "staffs" and self._has_keyword(normalized, self._LIST_KEYWORDS["staffs"]):
            intent = "list_staff"
        elif table == "staffs" and self._has_keyword(normalized, self._COUNT_KEYWORDS["staffs"]):
            intent = "count_staff"
        elif table == "lab_results":
            intent = "lab_results"
        elif table == "labbilling":
            intent = "billing"

        return Resolution(intent=intent, table=table, field=field, person=person)

    # ------------------------------------------------------------------ helpers

    def _tokenize(self, text: str) -> list[str]:
        return re.findall(r"[a-z]+", text)

    def _has_keyword(self, text: str, keywords: Iterable[str]) -> bool:
        for keyword in keywords:
            if keyword in text:
                return True
        return False

    def _guess_table(self, normalized: str, tokens: Iterable[str]) -> Optional[str]:
        for table, keywords in self._TABLE_KEYWORDS.items():
            if any(keyword in normalized for keyword in keywords):
                return table
        if "lab" in normalized and "bill" in normalized:
            return "labbilling"
        if "lab" in normalized or "test" in normalized:
            return "lab_results"
        if any(token in {"employee", "staff", "emp"} for token in tokens):
            return "staffs"
        return None

    def _guess_field(self, normalized: str, tokens: Iterable[str]) -> Optional[str]:
        best_field: Optional[str] = None
        best_score = 0.0

        for field, synonyms in self._FIELD_SYNONYMS.items():
            for synonym in synonyms:
                if synonym in normalized:
                    score = len(synonym)
                else:
                    parts = synonym.split()
                    if not parts:
                        continue
                    if all(part in normalized for part in parts):
                        score = len(parts)
                    elif len(parts) == 1 and any(
                        difflib.SequenceMatcher(None, parts[0], token).ratio() >= 0.85 for token in tokens
                    ):
                        score = 0.8
                    else:
                        continue
                if score > best_score:
                    best_score = score
                    best_field = field
        return best_field

    def _guess_person(self, normalized: str, name_lookup: Optional[Dict[str, str]]) -> Optional[str]:
        if not name_lookup:
            return None
        for alias, canonical in name_lookup.items():
            if alias in normalized:
                return canonical
        return None
