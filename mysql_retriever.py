"""Simple MySQL data access layer with resilient keyword handling."""

from __future__ import annotations

import difflib
import re
from collections import Counter
from typing import Iterable, List, Optional

try:
    import mysql.connector
    from mysql.connector import Error
except ModuleNotFoundError:  # pragma: no cover - runtime fallback
    mysql = None
    Error = Exception  # type: ignore[assignment]

from hybrid_config import HybridConfig
from semantic_resolver import IntentResolver, Resolution


_BASE_KEYWORDS = {
    "employee", "employees", "staff", "doctor", "nurse",
    "department", "team", "member", "role", "lab", "labs",
    "test", "tests", "result", "results", "investigation",
    "billing", "bill", "payment", "invoice"
}

_KEYWORD_PHRASES = (
    "who works",
    "show me",
    "list the",
    "tell me",
    "give me",
    "from the",
    "in my staff table",
    "in my lab results table",
)


_COUNT_KEYWORDS = {"how many", "number of", "count of", "total"}
_ROLE_KEYWORDS = {"role", "roles", "titles", "positions", "job titles", "job title"}
_ID_KEYWORDS = {"id", "ids", "employee id", "employee ids"}
_EMPLOYEE_LIST_PHRASES = {
    "who works",
    "list employees",
    "show employees",
    "show all employees",
    "list the employees",
    "give me the employees",
    "show the staff",
    "list staff",
}
_DEPARTMENT_LIST_PHRASES = {
    "list departments",
    "show departments",
    "what departments",
    "which departments",
    "departments do we have",
    "list all departments",
}
_COUNT_DEPARTMENTS_PHRASES = {
    "how many departments",
    "number of departments",
    "count of departments",
}
_EMAIL_PHRASES = {
    "email",
    "emails",
    "email addresses",
    "contact",
    "contacts",
    "contact details",
}
_HEADCOUNT_TOKENS = {"employees", "employee", "headcount", "staff", "emps", "team", "people"}
_DEPARTMENT_TOKENS = {"departments", "teams", "divisions", "functions"}
_LAB_TOKENS = {
    "lab",
    "labs",
    "laboratory",
    "result",
    "results",
    "test",
    "tests",
    "investigation",
    "investigations",
    "report",
    "reports",
    "patient",
    "patients",
}
_BILLING_TOKENS = {
    "bill",
    "billing",
    "invoice",
    "payment",
    "charges",
    "fee",
    "fees",
    "discount",
    "gst",
    "paid",
    "unpaid",
}

_DEPARTMENT_SYNONYMS = {
    "HR": {
        "hr",
        "human resources",
        "people ops",
        "talent",
        "human resource",
        "hr team",
        "hr department",
    },
    "Engineering": {
        "engineering",
        "engg",
        "tech",
        "technology",
        "developers",
        "software",
        "dev team",
        "engineering department",
        "it department",
    },
    "IT": {
        "it",
        "information technology",
        "infra",
        "network",
        "systems",
    },
    "Support": {
        "support",
        "customer support",
        "customer care",
        "helpdesk",
        "service desk",
    },
    "Operations": {
        "operations",
        "ops",
        "logistics",
        "admin",
    },
    "Sales": {
        "sales",
        "business development",
        "bd",
        "account executives",
    },
    "Marketing": {
        "marketing",
        "brand",
        "growth",
        "communications",
    },
    "Finance": {
        "finance",
        "accounts",
        "accounting",
        "fin dept",
    },
    "Product": {
        "product",
        "product management",
        "pm team",
    },
    "DevOps": {
        "devops",
        "site reliability",
        "sre",
        "cloud operations",
        "platform ops",
    },
}


def _normalize_text(text: str) -> str:
    return re.sub(r"[^a-z0-9\s]", " ", text.lower())


def _tokenize(text: str) -> List[str]:
    return [token for token in _normalize_text(text).split() if token]


def _has_similar_token(tokens: Iterable[str], candidates: Iterable[str], cutoff: float = 0.78) -> bool:
    candidate_list = list(candidates)
    for token in tokens:
        if difflib.get_close_matches(token, candidate_list, n=1, cutoff=cutoff):
            return True
    return False


def _contains_keywords(
    normalized: str,
    tokens: Iterable[str],
    phrases: Iterable[str],
    words: Iterable[str] = (),
    *,
    allow_fuzzy: bool = True,
) -> bool:
    for phrase in phrases:
        if phrase in normalized:
            return True
    word_set = set(words)
    token_set = set(tokens)
    if word_set & token_set:
        return True
    if allow_fuzzy:
        return _has_similar_token(token_set, word_set)
    return False


def _build_department_indexes(synonyms: dict[str, Iterable[str]]) -> tuple[dict[str, str], set[str]]:
    alias_map: dict[str, str] = {}
    alias_tokens: set[str] = set()

    for canonical, values in synonyms.items():
        for phrase in values:
            normalized = _normalize_text(phrase)
            alias_map[normalized] = canonical
            alias_tokens.update(normalized.split())

    return alias_map, alias_tokens


_DEPARTMENT_ALIAS_MAP, _DEPARTMENT_TOKEN_SET = _build_department_indexes(_DEPARTMENT_SYNONYMS)
_KEYWORD_TOKEN_SET = _BASE_KEYWORDS | _DEPARTMENT_TOKEN_SET
_GENERIC_TOKENS = {
    "department",
    "team",
    "staff",
    "members",
    "member",
    "are",
    "there",
    "how",
    "many",
    "position",
    "positions",
}

_NAME_STOPWORDS = {
    "give",
    "show",
    "tell",
    "me",
    "the",
    "please",
    "email",
    "phone",
    "information",
    "details",
    "info",
    "about",
    "employee",
    "staff",
    "id",
    "what",
    "is",
    "of",
    "for",
    "contact",
    "name",
}

_STAFF_FIELD_MAP = {
    "first name": "first_name",
    "middle name": "middle_name",
    "last name": "last_name",
    "qualification": "qualification",
    "email": "email",
    "phone": "phone",
    "phone number": "phone",
    "contact number": "phone",
    "gender": "gender",
    "department": "department_id",
    "role": "role_id",
    "designation": "designation_id",
    "employee type": "employee_type",
    "employee id": "employee_id",
    "emp id": "employee_id",
    "empid": "employee_id",
    "emp": "employee_id",
    "blood group": "blood_group",
    "date of birth": "date_of_birth",
    "date of joining": "date_of_joining",
    "work experience": "work_exp",
    "experience": "work_exp",
    "years of experience": "work_exp",
    "doctor fee": "doctor_fee",
    "doctor registration": "doctor_registration_no",
    "doctor registration number": "doctor_registration_no",
}


class MySQLRetriever:
    """Fetches employee-style data exclusively from MySQL."""

    def __init__(self) -> None:
        if mysql is None:
            raise RuntimeError(
                "mysql-connector-python is required but not installed. Install it and restart the app."
            )

        try:
            print("Connecting to MySQL...")
            self.conn = mysql.connector.connect(
                host=HybridConfig.MYSQL_HOST,
                port=HybridConfig.MYSQL_PORT,
                user=HybridConfig.MYSQL_USER,
                password=HybridConfig.MYSQL_PASSWORD,
                database=HybridConfig.MYSQL_DATABASE,
            )
            self.cursor = self.conn.cursor(dictionary=True)
            print("MySQL connection established.")
        except Error as exc:
            raise RuntimeError(f"Unable to connect to MySQL: {exc}") from exc

        self._all_rows: List[dict] = []
        self._name_lookup: dict[str, str] = {}
        self._name_tokens: set[str] = set()
        self._table_columns_cache: dict[str, set[str]] = {}
        self.intent_resolver = IntentResolver()
        self._refresh_all_rows()

    # ------------------------------------------------------------------ helpers
    def _refresh_all_rows(self) -> None:
        """Load staff rows and normalise the schema for downstream queries."""

        self._name_lookup.clear()
        self._name_tokens.clear()

        staffs_rows: List[dict] = []
        try:
            self.cursor.execute(
                """
                SELECT
                    id,
                    employee_id,
                    first_name,
                    middle_name,
                    last_name,
                    email,
                    phone,
                    department_id,
                    designation_id,
                    role_id,
                    employee_type
                FROM staffs
                ORDER BY id
                """
            )
            staffs_rows = self.cursor.fetchall()
        except Error as exc:
            # Fall back to legacy employees schema for backwards compatibility.
            if "doesn't exist" not in str(exc).lower():
                raise RuntimeError(f"Unable to load staff data: {exc}") from exc
            try:
                self.cursor.execute(
                    """
                    SELECT
                        id,
                        name,
                        department,
                        COALESCE(role, position) AS role,
                        email
                    FROM employees
                    ORDER BY id
                    """
                )
                legacy_rows = self.cursor.fetchall()
            except Error as legacy_exc:
                raise RuntimeError(
                    "Unable to load employee data from either the new 'staffs' table or the legacy "
                    f"'employees' table: {legacy_exc}"
                ) from legacy_exc

            self._all_rows = [
                {
                    "id": row.get("id"),
                    "employee_id": row.get("id"),
                    "name": row.get("name"),
                    "department": row.get("department"),
                    "role": row.get("role"),
                    "email": row.get("email"),
                }
                for row in legacy_rows
                if row.get("name")
            ]

        for row in self._all_rows:
            if row.get("name"):
                self._register_name(row["name"])
        return

        # Build lookup tables for related metadata.
        department_lookup = self._build_lookup_table(
            "departments", label_candidates=("department_name", "name", "title")
        )
        designation_lookup = self._build_lookup_table(
            "staff_designations", label_candidates=("designation_name", "name", "title")
        )
        role_lookup = self._build_lookup_table("roles", label_candidates=("name", "role_name", "title"))

        normalised_rows: List[dict] = []
        for row in staffs_rows:
            name = self._compose_name(row.get("first_name"), row.get("middle_name"), row.get("last_name"))
            if not name:
                continue

            department_id = row.get("department_id")
            designation_id = row.get("designation_id")
            role_id = row.get("role_id")

            department = department_lookup.get(department_id) if department_id is not None else None
            role = None
            if designation_id is not None:
                role = designation_lookup.get(designation_id)
            if not role and role_id is not None:
                role = role_lookup.get(role_id)
            if not role:
                role = row.get("employee_type")

            record = {
                "id": row.get("id"),
                "employee_id": row.get("employee_id"),
                "name": name,
                "department": department or "",
                "role": role or "",
                "email": row.get("email"),
                "phone": row.get("phone"),
                "department_id": department_id,
                "designation_id": designation_id,
                "role_id": role_id,
                "employee_type": row.get("employee_type"),
            }
            normalised_rows.append(record)
            self._register_name(name)

        self._all_rows = normalised_rows

    def _get_table_columns(self, table: str) -> set[str]:
        cached = self._table_columns_cache.get(table)
        if cached is not None:
            return cached

        try:
            self.cursor.execute(f"SHOW COLUMNS FROM `{table}`")
            rows = self.cursor.fetchall()
        except Error:
            self._table_columns_cache[table] = set()
            return set()

        columns = {
            row["Field"]
            for row in rows
            if isinstance(row, dict) and "Field" in row and row.get("Field")
        }
        self._table_columns_cache[table] = columns
        return columns

    def _build_lookup_table(
        self,
        table: str,
        *,
        id_column: str = "id",
        label_candidates: Iterable[str] = ("name", "title", "description"),
    ) -> dict[int, str]:
        columns = self._get_table_columns(table)
        if not columns or id_column not in columns:
            return {}

        available = [col for col in label_candidates if col in columns]
        if available:
            null_guard = ", ".join(f"NULLIF(`{col}`, '')" for col in available)
            label_expr = f"COALESCE({null_guard}, CAST(`{id_column}` AS CHAR)) AS label"
        else:
            label_expr = f"CAST(`{id_column}` AS CHAR) AS label"

        sql = f"SELECT `{id_column}` AS id, {label_expr} FROM `{table}`"
        try:
            self.cursor.execute(sql)
            rows = self.cursor.fetchall()
        except Error:
            return {}

        lookup: dict[int, str] = {}
        for row in rows:
            if not isinstance(row, dict):
                continue
            key = row.get("id")
            if key is None:
                continue
            label = (row.get("label") or "").strip()
            if not label:
                label = f"{table.title()} #{key}"
            lookup[key] = label
        return lookup

    @staticmethod
    def _compose_name(first: Optional[str], middle: Optional[str], last: Optional[str]) -> str:
        parts = [part.strip() for part in (first, middle, last) if part and part.strip()]
        return " ".join(parts)

    @staticmethod
    def _prepare_rows(rows: Iterable[dict]) -> List[dict]:
        display_keys = ("id", "employee_id", "name", "department", "role", "email", "phone")
        prepared: List[dict] = []
        for row in rows:
            entry = {}
            for key in display_keys:
                value = row.get(key)
                if value not in (None, ""):
                    entry[key] = value
            if entry:
                prepared.append(entry)
        return prepared

    def _filter_by_department(self, department: Optional[str]) -> List[dict]:
        if not department:
            return list(self._all_rows)
        normalized = department.lower()
        return [
            row
            for row in self._all_rows
            if row.get("department", "").lower() == normalized
        ]

    def _fetch_staff_full_row(self, employee_id: str) -> Optional[dict]:
        try:
            self.cursor.execute(
                "SELECT *, CONCAT_WS(' ', first_name, middle_name, last_name) AS full_name "
                "FROM staffs WHERE employee_id = %s LIMIT 1",
                (employee_id,),
            )
            return self.cursor.fetchone()
        except Error:
            return None

    def _fetch_staff_by_name(self, name: str) -> Optional[dict]:
        try:
            self.cursor.execute(
                """
                SELECT *, CONCAT_WS(' ', first_name, middle_name, last_name) AS full_name
                FROM staffs
                WHERE CONCAT_WS(' ', first_name, middle_name, last_name) LIKE %s
                LIMIT 1
                """,
                (f"%{name}%",),
            )
            return self.cursor.fetchone()
        except Error:
            return None

    def _find_best_staff_match(self, question: str) -> Optional[dict]:
        tokens = [
            token
            for token in _tokenize(question)
            if len(token) > 1 and token not in _NAME_STOPWORDS
        ]
        if not tokens:
            return None

        like_phrase = "%" + " ".join(tokens) + "%"
        try:
            self.cursor.execute(
                """
                SELECT *, CONCAT_WS(' ', first_name, middle_name, last_name) AS full_name
                FROM staffs
                WHERE CONCAT_WS(' ', first_name, middle_name, last_name) LIKE %s
                LIMIT 1
                """,
                (like_phrase,),
            )
            row = self.cursor.fetchone()
            if row:
                return row
        except Error:
            pass

        query_name = " ".join(tokens)
        best_row: Optional[dict] = None
        best_score = 0.0

        for row in self._all_rows:
            candidate = row.get("name") or self._staff_subject(row)
            if not candidate:
                continue
            score = difflib.SequenceMatcher(
                None, query_name.lower(), candidate.lower()
            ).ratio()
            if score > best_score:
                best_score = score
                best_row = row

        if best_row and best_row.get("employee_id") and best_score >= 0.5:
            full_row = self._fetch_staff_full_row(best_row["employee_id"])
            return full_row or best_row
        return None

    def _staff_subject(self, row: dict) -> str:
        full = row.get("full_name")
        if full:
            return full
        name = " ".join(
            part
            for part in (
                row.get("first_name"),
                row.get("middle_name"),
                row.get("last_name"),
            )
            if part
        ).strip()
        if name:
            return name
        return row.get("employee_id", "the employee")

    def _format_staff_attribute(
        self,
        question: str,
        row: dict,
        resolved_field: Optional[str] = None,
    ) -> str:
        question_lower = question.lower()

        if resolved_field and resolved_field in row:
            value = row.get(resolved_field)
            subject = self._staff_subject(row)
            label = resolved_field.replace("_", " ").title()
            return f"{label} of {subject}: {value}"

        for keyword, field in _STAFF_FIELD_MAP.items():
            if keyword in question_lower and field in row:
                value = row.get(field)
                subject = self._staff_subject(row)
                display_keyword = keyword.replace("_", " ").title()
                return f"{display_keyword} of {subject}: {value}"

        return self._format_full_record("staffs", row)

    def _format_full_record(self, table: str, row: dict) -> str:
        lines = []
        for key, value in row.items():
            if isinstance(value, (bytes, bytearray)):
                try:
                    value = value.decode("utf-8", errors="ignore")
                except Exception:
                    value = str(value)
            label = key.replace("_", " ").title()
            lines.append(f"{label}: {value}")

        header = f"Complete {table.replace('_', ' ').title()} Record"
        if table == "staffs":
            subject = self._staff_subject(row)
            if subject:
                header += f": {subject}"
        return header + "\n" + "\n".join(lines)

    @staticmethod
    def _matches_keywords(tokens: Iterable[str], keyword_pool: Iterable[str]) -> bool:
        if any(token in keyword_pool for token in tokens):
            return True
        return _has_similar_token(tokens, keyword_pool)

    def _matches(self, question: str) -> bool:
        normalized = _normalize_text(question)
        tokens = _tokenize(question)

        if any(phrase in normalized for phrase in _KEYWORD_PHRASES):
            return True

        dynamic_keywords = _KEYWORD_TOKEN_SET | self._name_tokens
        if self._matches_keywords(tokens, dynamic_keywords):
            return True

        for alias in self._name_lookup:
            if alias and alias in normalized:
                return True

        return False

    def _parse_intent(self, question: str) -> dict:
        normalized = _normalize_text(question)
        tokens = set(_tokenize(question))
        person = self._extract_person(question)
        department = self._extract_department(question)

        if person:
            return {"intent": "employee_lookup", "person": person, "department": department}

        count_phrases = (
            "how many",
            "count of",
            "number of",
            "total employees",
            "total staff",
        )
        list_phrases = (
            "show all employees",
            "show employees",
            "list employees",
            "display employees",
            "show all staff",
            "list staff",
            "staff list",
            "all employees",
            "give me employees",
            "show staff members",
        )

        if any(phrase in normalized for phrase in list_phrases):
            return {"intent": "list_employees", "department": department}

        if any(phrase in normalized for phrase in count_phrases):
            return {"intent": "count_employees", "department": department}

        if _contains_keywords(normalized, tokens, _COUNT_DEPARTMENTS_PHRASES, _DEPARTMENT_TOKENS):
            return {"intent": "count_departments"}

        if _contains_keywords(normalized, tokens, _DEPARTMENT_LIST_PHRASES, _DEPARTMENT_TOKENS):
            return {"intent": "list_departments"}

        if _contains_keywords(normalized, tokens, _ROLE_KEYWORDS, {"roles", "role", "positions", "titles"}):
            return {"intent": "list_roles", "department": department}

        if _contains_keywords(normalized, tokens, _EMAIL_PHRASES, {"email", "emails", "contact", "contacts"}):
            return {"intent": "list_emails", "department": department}

        if _contains_keywords(normalized, tokens, _ID_KEYWORDS, {"id", "ids"}, allow_fuzzy=False):
            return {"intent": "list_ids", "department": department}

        if _contains_keywords(normalized, tokens, _EMPLOYEE_LIST_PHRASES, _HEADCOUNT_TOKENS):
            return {"intent": "list_employees", "department": department}

        lab_keywords = {"lab", "labs", "test", "tests", "investigation", "results", "reports"}
        if any(keyword in normalized for keyword in lab_keywords):
            return {"intent": "lab_results", "department": department}

        billing_keywords = {"billing", "bill", "invoice", "payment", "charges", "fees"}
        if any(keyword in normalized for keyword in billing_keywords):
            return {"intent": "billing", "department": department}

        if "employee" in normalized or "employees" in normalized or "staff" in normalized:
            if any(phrase in normalized for phrase in count_phrases):
                return {"intent": "count_employees", "department": department}
            return {"intent": "list_employees", "department": department}

        return {"intent": "generic", "department": department, "person": person}

    # ------------------------------------------------------------------- public
    def query(self, question: str) -> Optional[dict]:
        self._refresh_all_rows()
        normalized = _normalize_text(question)
        print(f"🧠 MySQL Retriever received query: {question}")

        resolution = self.intent_resolver.resolve(question, self._name_lookup)
        resolved_field = resolution.field
        resolved_person = resolution.person or self._extract_person(question)
        resolved_table = resolution.table
        resolved_intent = resolution.intent

        direct_employee_info = self._query_by_employee_id_or_name(
            question, resolved_field, resolved_person
        )
        if direct_employee_info:
            return direct_employee_info

        if resolved_table == "staffs" or resolved_intent == "staff_attribute":
            staff_result = self._query_staff_table(question, resolved_field, resolved_person)
            if staff_result:
                return staff_result

        lab_response = self._query_lab_results(question)
        if lab_response:
            return lab_response

        billing_response = self._query_billing(question)
        if billing_response:
            return billing_response

        if not self._matches(question):
            return None

        intent = self._parse_intent(question)
        intent_type = intent.get("intent")
        department = intent.get("department")

        if intent_type == "employee_lookup":
            rows = self._query_by_person(intent["person"])
            if rows:
                return {"rows": rows}
            return {"summary": f"No employee named {intent['person']} was found in MySQL.", "rows": []}

        if intent_type == "count_employees":
            return self._aggregate_count(department)

        if intent_type == "count_departments":
            return self._count_departments()

        if intent_type == "list_departments":
            return self._list_departments()

        if intent_type == "list_roles":
            return self._aggregate_roles(department)

        if intent_type == "list_emails":
            return self._list_emails(department)

        if intent_type == "list_ids":
            return self._aggregate_ids(department)

        if intent_type == "list_employees":
            rows = self._query_by_department_or_keyword(question, department)
            if rows:
                return {"rows": rows}
            return {"summary": "No employees matched that request.", "rows": []}

        rows = self._query_by_department_or_keyword(question, department)
        return {"rows": rows}

    def _intelligent_auto_query(self, question: str) -> Optional[dict]:
        normalized = _normalize_text(question)
        try:
            self.cursor.execute(
                """
                SELECT TABLE_NAME, COLUMN_NAME
                FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_SCHEMA = DATABASE()
                """
            )
            schema = self.cursor.fetchall()
        except Error:
            return None

        table_columns: dict[str, list[str]] = {}
        for row in schema:
            table_columns.setdefault(row["TABLE_NAME"], []).append(row["COLUMN_NAME"])

        matched_table = None
        matched_columns: list[str] = []

        for table, columns in table_columns.items():
            for column in columns:
                human = column.replace("_", " ")
                if human in normalized or column in normalized:
                    matched_table = table
                    matched_columns.append(column)

        if "show all" in normalized or "all information" in normalized or "details" in normalized:
            if matched_table:
                matched_columns = ["*"]

        if not matched_table:
            return None

        emp_match = re.search(r"(emp\s*\d{1,5}|emp\d{1,5})", normalized)
        case_match = re.search(r"case\s*[_\-]?\s*\w+", normalized)
        name_match = re.search(r"[A-Z][a-z]+\s?[A-Z]?[a-z]+", question)

        condition = ""
        params: tuple | None = None

        if emp_match:
            emp_id = emp_match.group(0).replace(" ", "").upper()
            condition = "employee_id = %s"
            params = (emp_id,)
        elif case_match:
            case_id = case_match.group(0).split()[-1]
            condition = "case_id = %s"
            params = (case_id,)
        elif "patient" in normalized or matched_table in {"lab_results", "labbilling"}:
            if name_match:
                patient_name = name_match.group(0)
                condition = "patient_name LIKE %s"
                params = (f"%{patient_name}%",)
        elif matched_table == "staffs":
            if name_match:
                emp_name = name_match.group(0).split()[0]
                condition = "(first_name LIKE %s OR last_name LIKE %s)"
                params = (f"%{emp_name}%", f"%{emp_name}%")

        select_clause = ", ".join(matched_columns) if matched_columns else "*"
        sql = f"SELECT {select_clause} FROM {matched_table}"
        if condition:
            sql += f" WHERE {condition}"
        sql += " LIMIT 10"

        try:
            self.cursor.execute(sql, params or ())
            rows = self.cursor.fetchall()
        except Error as exc:
            return {"summary": f"MySQL error: {exc}", "rows": []}

        if not rows:
            return None

        lines = []
        for row in rows:
            if matched_columns == ["*"] or not matched_columns:
                desc = ", ".join(
                    f"{key.replace('_', ' ').title()}: {value}"
                    for key, value in row.items()
                    if value not in (None, b"")
                )
            else:
                desc = ", ".join(
                    f"{col.replace('_', ' ').title()}: {row.get(col)}"
                    for col in matched_columns
                )
            lines.append(f"- {desc}")

        summary = f"Results from table '{matched_table}':\n" + "\n".join(lines[:5])
        return {"summary": summary, "rows": rows}

    def _query_staff_table(
        self,
        question: str,
        resolved_field: Optional[str] = None,
        resolved_person: Optional[str] = None,
    ) -> Optional[dict]:
        normalized = _normalize_text(question)

        if "how many" in normalized or "count" in normalized:
            try:
                self.cursor.execute("SELECT COUNT(*) AS total FROM staffs")
                total = self.cursor.fetchone()["total"]
            except Error as exc:
                return {"summary": f"MySQL error while counting staff: {exc}", "rows": []}
            return {"summary": f"There are {total} employees in total.", "rows": []}

        if "show all" in normalized or "list all" in normalized or "all employees" in normalized:
            try:
                self.cursor.execute("SELECT * FROM staffs LIMIT 100")
                rows = self.cursor.fetchall()
            except Error as exc:
                return {"summary": f"MySQL error while listing staff: {exc}", "rows": []}

            summaries = [self._format_full_record("staffs", row) for row in rows]
            summary = "All Employees (first 100):\n\n" + "\n\n".join(summaries)
            return {"summary": summary.strip(), "rows": rows}

        try:
            self.cursor.execute("SHOW COLUMNS FROM staffs")
            columns = [c["Field"].lower() for c in self.cursor.fetchall()]
        except Error as exc:
            return {"summary": f"MySQL error while introspecting staff columns: {exc}", "rows": []}

        matched_columns: list[str] = []
        for col in columns:
            spaced = col.replace("_", " ")
            if col in normalized or spaced in normalized:
                matched_columns.append(col)

        emp_id_match = re.search(r"(emp\s*\d{1,6}|emp\d{1,6})", normalized)
        name_match = re.search(r"(?:of|for|about)\s+([a-zA-Z\s\.]+)", question)

        candidate_row: Optional[dict] = None

        if emp_id_match:
            employee_id = emp_id_match.group(0).replace(" ", "").upper()
            candidate_row = self._fetch_staff_full_row(employee_id)
            if candidate_row:
                summary = self._format_staff_attribute(question, candidate_row, resolved_field or "employee_id")
                return {"summary": summary, "rows": [candidate_row]}

        if resolved_person:
            candidate_row = self._fetch_staff_by_name(resolved_person)

        if not candidate_row and name_match:
            full_name = name_match.group(1).strip()
            candidate_row = self._fetch_staff_by_name(full_name)

        if not candidate_row:
            candidate_row = self._find_best_staff_match(question)

        if candidate_row:
            summary = self._format_staff_attribute(question, candidate_row, resolved_field)
            return {"summary": summary, "rows": [candidate_row]}

        if matched_columns:
            column = matched_columns[0]
            try:
                if emp_id_match:
                    employee_id = emp_id_match.group(0).replace(" ", "").upper()
                    self.cursor.execute(
                        """
                        SELECT *, CONCAT_WS(' ', first_name, middle_name, last_name) AS full_name
                        FROM staffs
                        WHERE employee_id = %s
                        LIMIT 1
                        """,
                        (employee_id,),
                    )
                elif name_match:
                    person = name_match.group(1).strip()
                    self.cursor.execute(
                        """
                        SELECT *, CONCAT_WS(' ', first_name, middle_name, last_name) AS full_name
                        FROM staffs
                        WHERE CONCAT_WS(' ', first_name, middle_name, last_name) LIKE %s
                        LIMIT 1
                        """,
                        (f"%{person}%",),
                    )
                else:
                    hint_row = self._find_best_staff_match(question)
                    if not hint_row or not hint_row.get("employee_id"):
                        return None
                    self.cursor.execute(
                        """
                        SELECT *, CONCAT_WS(' ', first_name, middle_name, last_name) AS full_name
                        FROM staffs
                        WHERE employee_id = %s
                        LIMIT 1
                        """,
                        (hint_row["employee_id"],),
                    )
                row = self.cursor.fetchone()
            except Error as exc:
                return {"summary": f"MySQL error while fetching employee info: {exc}", "rows": []}

            if row:
                summary = self._format_staff_attribute(question, row, resolved_field or column)
                return {"summary": summary, "rows": [row]}

        if "joined after" in normalized:
            year_match = re.search(r"\b(20\d{2})\b", normalized)
            if year_match:
                year = int(year_match.group(1))
                try:
                    self.cursor.execute(
                        """
                        SELECT employee_id, first_name, last_name, date_of_joining
                        FROM staffs
                        WHERE YEAR(date_of_joining) > %s
                        """,
                        (year,),
                    )
                    rows = self.cursor.fetchall()
                except Error as exc:
                    return {"summary": f"MySQL error while filtering staff by date: {exc}", "rows": []}

                if rows:
                    summary = f"Employees who joined after {year}:\n"
                    for r in rows:
                        summary += (
                            f"- {r['employee_id']}: "
                            f"{r['first_name']} {r['last_name']} "
                            f"(Joined {r['date_of_joining']})\n"
                        )
                    return {"summary": summary.strip(), "rows": rows}

        return None

    # --------------------------------------------------------------- query paths
    def _query_by_department_or_keyword(self, question: str, department: Optional[str]) -> List[dict]:
        normalized = _normalize_text(question)
        direct_list_phrases = (
            "show all employees",
            "show employees",
            "list employees",
            "display employees",
            "show all staff",
            "list staff",
            "staff list",
            "all employees",
            "give me employees",
        )

        if department:
            scoped = self._filter_by_department(department)
            return self._prepare_rows(scoped)

        if any(phrase in normalized for phrase in direct_list_phrases):
            return self._prepare_rows(self._all_rows)

        tokens = {token for token in _tokenize(question) if len(token) > 1}
        matches: List[dict] = []

        for row in self._all_rows:
            haystack_parts = [
                row.get("name"),
                row.get("employee_id"),
                row.get("department"),
                row.get("role"),
                row.get("employee_type"),
                row.get("email"),
            ]
            haystack = " ".join(part.lower() for part in haystack_parts if part)

            if normalized and normalized in haystack:
                matches.append(row)
                continue

            if tokens and any(token in haystack for token in tokens):
                matches.append(row)

        if not matches and tokens:
            for row in self._all_rows:
                name_tokens = _tokenize(row.get("name", ""))
                if _has_similar_token(tokens, name_tokens):
                    matches.append(row)

        if not matches:
            return []

        return self._prepare_rows(matches)

    def _query_by_person(self, person: str) -> List[dict]:
        if not person:
            return []

        normalized_person = _normalize_text(person)
        matches = [
            row
            for row in self._all_rows
            if _normalize_text(row.get("name", "")) == normalized_person
        ]
        if matches:
            return self._prepare_rows(matches)

        candidate = self._name_lookup.get(normalized_person)
        if candidate:
            matches = [row for row in self._all_rows if row.get("name") == candidate]
            if matches:
                return self._prepare_rows(matches)

        tokens = _tokenize(person)
        fuzzy_matches = []
        for row in self._all_rows:
            name_tokens = _tokenize(row.get("name", ""))
            if _has_similar_token(tokens, name_tokens):
                fuzzy_matches.append(row)

        return self._prepare_rows(fuzzy_matches)

    def _query_by_employee_id_or_name(
        self,
        question: str,
        resolved_field: Optional[str] = None,
        resolved_person: Optional[str] = None,
    ) -> Optional[dict]:
        normalized = _normalize_text(question)
        emp_id_match = re.search(r"(emp\s*\d{1,5}|emp\d{1,5})", normalized)

        if emp_id_match:
            employee_id = emp_id_match.group(0).replace(" ", "").upper()
            row = self._fetch_staff_full_row(employee_id)
            if row:
                summary = self._format_staff_attribute(question, row, resolved_field)
                return {"summary": summary, "rows": [row]}

        if resolved_person:
            row = self._fetch_staff_by_name(resolved_person)
            if row:
                summary = self._format_staff_attribute(question, row, resolved_field)
                return {"summary": summary, "rows": [row]}

        for alias, canonical in self._name_lookup.items():
            if alias and alias in normalized:
                match = next((item for item in self._all_rows if item.get("name") == canonical), None)
                if match and match.get("employee_id"):
                    row = self._fetch_staff_full_row(match["employee_id"])
                    if row:
                        summary = self._format_staff_attribute(question, row, resolved_field)
                        return {"summary": summary, "rows": [row]}

        candidate_row = self._find_best_staff_match(question)
        if candidate_row:
            summary = self._format_staff_attribute(question, candidate_row, resolved_field)
            return {"summary": summary, "rows": [candidate_row]}

        return None

    def _query_lab_results(self, question: str) -> Optional[dict]:
        normalized = _normalize_text(question)
        tokens = set(_tokenize(question))
        if not (tokens & _LAB_TOKENS or "lab result" in normalized or "test result" in normalized):
            return None

        columns = self._get_table_columns("lab_results")
        if not columns:
            return None

        field_preferences = [
            "patient_name",
            "test_name",
            "investigation_name",
            "actual_value",
            "unit",
            "range_interpretation",
            "test_date",
            "test_time",
            "diagnostic_doc_name",
            "status",
        ]
        available_fields = [field for field in field_preferences if field in columns]
        if not available_fields:
            return None

        order_candidate = next(
            (col for col in ("test_date", "updatedAt", "createdAt", "id") if col in columns),
            "id",
        )

        field_sql = ", ".join(f"`{field}`" for field in available_fields)
        sql = (
            f"SELECT {field_sql} FROM `lab_results` "
            f"ORDER BY `{order_candidate}` DESC LIMIT 10"
        )

        try:
            self.cursor.execute(sql)
            rows = self.cursor.fetchall()
        except Error:
            return None

        if not rows:
            return {"summary": "No lab results found in MySQL.", "rows": []}

        lines = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            patient = row.get("patient_name") or "Unknown patient"
            test = row.get("test_name") or row.get("investigation_name") or "Unknown test"

            value = row.get("actual_value")
            unit = row.get("unit")
            interpretation = row.get("range_interpretation")
            doctor = row.get("diagnostic_doc_name")
            status = row.get("status")

            test_date = row.get("test_date")
            test_time = row.get("test_time")

            parts: List[str] = [f"{patient}: {test}"]
            if value is not None or unit:
                value_str = str(value) if value is not None else ""
                if unit:
                    value_str = f"{value_str} {unit}".strip()
                parts.append(f"result {value_str}".strip())
            if interpretation:
                parts.append(f"({interpretation})")

            if status:
                parts.append(f"status {status}")

            if test_date:
                date_str = str(test_date)
                if test_time:
                    date_str += f" {test_time}"
                parts.append(f"on {date_str}")

            if doctor:
                parts.append(f"reviewed by {doctor}")

            line = " ".join(part for part in parts if part)
            lines.append(f"- {line}")

        if not lines:
            return {"summary": "Lab results are available but could not be formatted.", "rows": []}

        summary = "Recent lab results:\n" + "\n".join(lines)
        return {"summary": summary, "rows": []}

    def _query_billing(self, question: str) -> Optional[dict]:
        normalized = _normalize_text(question)
        tokens = set(_tokenize(question))
        if not (tokens & _BILLING_TOKENS or "lab bill" in normalized or "payment status" in normalized):
            return None

        columns = self._get_table_columns("labbilling")
        if not columns:
            return None

        field_preferences = [
            "billingId",
            "patient_id",
            "department_name",
            "test_name",
            "standard_charges",
            "discount_percentage",
            "discount_amt",
            "discounted_price",
            "balance_amt",
            "payment_status",
            "payment_type",
            "amt_paid",
            "source",
            "status",
            "appointment_date",
            "appointment_time",
            "createdAt",
        ]
        available_fields = [field for field in field_preferences if field in columns]
        if not available_fields:
            return None

        order_candidate = next(
            (
                col
                for col in (
                    "createdAt",
                    "updatedAt",
                    "appointment_date",
                    "appointment_time",
                    "id",
                )
                if col in columns
            ),
            "id",
        )

        field_sql = ", ".join(f"`{field}`" for field in available_fields)
        sql = (
            f"SELECT {field_sql} FROM `labbilling` "
            f"ORDER BY `{order_candidate}` DESC LIMIT 10"
        )

        try:
            self.cursor.execute(sql)
            rows = self.cursor.fetchall()
        except Error:
            return None

        if not rows:
            return {"summary": "No laboratory billing records found in MySQL.", "rows": []}

        lines = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            billing_id = row.get("billingId") or row.get("id")
            patient_id = row.get("patient_id") or "Unknown patient"
            test_name = row.get("test_name") or row.get("department_name") or "Lab service"
            status = row.get("payment_status") or row.get("status") or "Unknown status"

            line_parts: List[str] = [
                f"Bill {billing_id}",
                f"for patient {patient_id}",
                f"({test_name})",
                f"status {status}",
            ]

            charges = row.get("standard_charges")
            discounted_price = row.get("discounted_price")
            balance = row.get("balance_amt")
            amt_paid = row.get("amt_paid")
            discount_pct = row.get("discount_percentage")

            monetary_details = []
            if charges is not None:
                monetary_details.append(f"charges {charges}")
            if discounted_price is not None:
                monetary_details.append(f"discounted {discounted_price}")
            if discount_pct:
                monetary_details.append(f"discount {discount_pct}")
            if amt_paid:
                monetary_details.append(f"paid {amt_paid}")
            if balance is not None:
                monetary_details.append(f"balance {balance}")
            if monetary_details:
                line_parts.append("; ".join(monetary_details))

            payment_type = row.get("payment_type")
            if payment_type:
                line_parts.append(f"payment type {payment_type}")

            appointment_date = row.get("appointment_date")
            appointment_time = row.get("appointment_time")
            created_at = row.get("createdAt")
            if appointment_date:
                date_str = str(appointment_date)
                if appointment_time:
                    date_str += f" {appointment_time}"
                line_parts.append(f"appointment {date_str}")
            elif created_at:
                line_parts.append(f"created {created_at}")

            line = " ".join(part for part in line_parts if part)
            lines.append(f"- {line}")

        summary = "Recent laboratory billing records:\n" + "\n".join(lines)
        return {"summary": summary, "rows": []}

    # ----------------------------------------------------------------- extractors
    def _extract_department(self, question: str) -> Optional[str]:
        normalized = _normalize_text(question)
        tokens = _tokenize(question)

        for alias, canonical in _DEPARTMENT_ALIAS_MAP.items():
            if alias in normalized:
                return canonical

        candidates: Counter[str] = Counter()
        for token in tokens:
            close = difflib.get_close_matches(token, _DEPARTMENT_TOKEN_SET, n=1, cutoff=0.75)
            if close:
                alias_token = close[0]
                if alias_token in _GENERIC_TOKENS:
                    continue
                for alias, canonical in _DEPARTMENT_ALIAS_MAP.items():
                    if alias_token in alias.split():
                        candidates[canonical] += 1

        if not candidates:
            return None

        best, score = candidates.most_common(1)[0]
        return best if score else None

    def _extract_person(self, question: str) -> Optional[str]:
        if not self._name_lookup:
            return None

        normalized = _normalize_text(question)
        tokens = _tokenize(question)

        for alias, canonical in self._name_lookup.items():
            if alias and alias in normalized:
                return canonical

        candidates: Counter[str] = Counter()
        for token in tokens:
            close = difflib.get_close_matches(token, self._name_tokens, n=2, cutoff=0.8)
            for alias_token in close:
                for alias, canonical in self._name_lookup.items():
                    if alias_token in alias.split():
                        candidates[canonical] += 1

        if not candidates:
            return None

        candidate, score = candidates.most_common(1)[0]
        return candidate if score else None

    # -------------------------------------------------------------- aggregations
    def _aggregate_response(self, aggregate: str, department: Optional[str]) -> dict:
        if aggregate == "count":
            return self._aggregate_count(department)
        if aggregate == "roles":
            return self._aggregate_roles(department)
        if aggregate == "ids":
            return self._aggregate_ids(department)
        return {"summary": "No data available."}

    def _aggregate_count(self, department: Optional[str]) -> dict:
        rows = self._filter_by_department(department)
        total = len(rows)
        descriptor = f" in the {department} department" if department else ""
        noun = "employee" if total == 1 else "employees"
        summary = f"There {'is' if total == 1 else 'are'} {total} {noun}{descriptor}."
        return {"summary": summary, "rows": []}

    def _aggregate_roles(self, department: Optional[str]) -> dict:
        rows = self._filter_by_department(department)
        roles = sorted(
            {
                row.get("role") or row.get("employee_type")
                for row in rows
                if (row.get("role") or row.get("employee_type"))
            }
        )

        if not roles:
            return {"summary": "No role information is available right now.", "rows": []}

        descriptor = f" in the {department} department" if department else ""
        summary = f"Roles{descriptor}: {', '.join(roles)}."
        return {"summary": summary, "rows": []}

    def _aggregate_ids(self, department: Optional[str]) -> dict:
        rows = self._filter_by_department(department)
        ids: List[str] = []
        for row in rows:
            identifier = row.get("employee_id") or row.get("id")
            if identifier is not None:
                ids.append(str(identifier))

        if not ids:
            descriptor = f" for the {department} department" if department else ""
            return {"summary": f"No employee IDs are available{descriptor}.", "rows": []}

        descriptor = f" in the {department} department" if department else ""
        if len(ids) <= 5:
            summary = f"Employee IDs{descriptor}: {', '.join(ids)}."
        else:
            summary = f"There are {len(ids)} employee IDs{descriptor}. Showing first 5: {', '.join(ids[:5])}."
        return {"summary": summary, "rows": []}

    def _count_departments(self) -> dict:
        departments = {
            row.get("department")
            for row in self._all_rows
            if row.get("department")
        }
        total = len(departments)
        noun = "department" if total == 1 else "departments"
        summary = f"There {'is' if total == 1 else 'are'} {total} {noun} registered."
        return {"summary": summary, "rows": []}

    def _list_departments(self) -> dict:
        departments = sorted(
            {
                row.get("department")
                for row in self._all_rows
                if row.get("department")
            }
        )
        if not departments:
            return {"summary": "No departments are currently registered in MySQL.", "rows": []}

        summary = f"Departments: {', '.join(departments)}."
        return {"summary": summary, "rows": []}

    def _list_emails(self, department: Optional[str]) -> dict:
        rows = self._filter_by_department(department) if department else list(self._all_rows)
        rows_with_email = [row for row in rows if row.get("email")]

        if not rows_with_email:
            descriptor = f" for the {department} department" if department else ""
            return {"summary": f"No email addresses are registered{descriptor}.", "rows": []}

        ordered = sorted(
            rows_with_email,
            key=lambda row: (
                (row.get("department") or "").lower(),
                (row.get("name") or "").lower(),
            ),
        )
        return {"rows": self._prepare_rows(ordered)}

    # -------------------------------------------------------------- bookkeeping
    def _register_name(self, name: str) -> None:
        normalized = _normalize_text(name)
        if not normalized:
            return
        self._name_lookup[normalized] = name
        self._name_tokens.update(normalized.split())

    def close(self) -> None:
        if hasattr(self, "cursor") and self.cursor:
            self.cursor.close()
        if hasattr(self, "conn") and self.conn:
            self.conn.close()

    def __del__(self) -> None:  # pragma: no cover - defensive cleanup
        try:
            self.close()
        except Error:
            pass

