"""Entry point for the hybrid RAG chatbot demo."""

from __future__ import annotations

from textwrap import dedent
from time import perf_counter

from hybrid_config import HybridConfig, ensure_directories
from mysql_retriever import MySQLRetriever
from qdrant_indexer import QdrantIndexer

try:
    from gpt4all import GPT4All
except ModuleNotFoundError:  # pragma: no cover - depends on local setup
    GPT4All = None


_DEFAULT_KNOWLEDGE = [
    "Gyro IT Solutions provides hospital management software called RxDx Streamline.",
    "RxDx Streamline automates billing, scheduling, and patient records.",
    "Gyro IT Solutions specializes in healthcare software development.",
]


class HybridChatbot:
    """Coordinates the SQL retriever, vector search, and the LLM."""

    def __init__(self) -> None:
        ensure_directories()
        print("Starting hybrid chatbot...")
        self.vector_db = QdrantIndexer()
        self.sql_db = MySQLRetriever()
        self.llm = self._load_llm()
        self.vector_db.build_index(_DEFAULT_KNOWLEDGE)
        print("Knowledge base ready.")

    def _load_llm(self):
        if GPT4All is None:
            print("GPT4All package missing; responses will use a templated fallback.")
            return None

        try:
            return GPT4All(
                HybridConfig.LLM_MODEL,
                model_path=str(HybridConfig.LLM_CACHE),
                allow_download=True,
                device=getattr(HybridConfig, "LLM_DEVICE", "cpu"),
            )
        except Exception as exc:  # pragma: no cover - runtime safeguard
            print(f"Failed to initialise GPT4All: {exc}. Using fallback responses.")
            return None

    def answer(self, question: str) -> str:
        mysql_data = self.sql_db.query(question)

        if mysql_data:
            if isinstance(mysql_data, dict):
                summary = mysql_data.get("summary")
                rows = mysql_data.get("rows") or []
            else:
                summary = None
                rows = mysql_data

            if rows:
                formatted_lines = []
                for row in rows[:10]:
                    name = row.get("name")
                    if not name:
                        name = " ".join(
                            part
                            for part in (
                                row.get("first_name"),
                                row.get("middle_name"),
                                row.get("last_name"),
                            )
                            if part
                        ).strip()
                    if not name:
                        name = row.get("employee_id", "Unknown")

                    department = row.get("department") or f"Dept ID {row.get('department_id', '-')}"
                    role = row.get("role") or row.get("employee_type", "-")
                    email = row.get("email", "-")
                    phone = row.get("phone", "-")
                    employee_id = row.get("employee_id", "-")

                    formatted_lines.append(
                        f"- {name} (Employee ID: {employee_id}) works in {department} as {role} "
                        f"(email: {email}, phone: {phone})"
                    )

                visible = len(formatted_lines)
                total = len(rows)
                context_lines = []
                if summary:
                    context_lines.append(summary)
                context_lines.append("Employee data:")
                context_lines.extend(formatted_lines)
                if total > visible:
                    context_lines.append(f"(showing {visible} of {total} employees)")
                context = "\n".join(context_lines)

                if self.llm:
                    prompt = dedent(
                        f"""
                        You are an assistant for Gyro IT Solutions.

                        Use the employee data provided below to answer the question.
                        Do not invent information; rely only on the supplied records.

                        DATA:
                        {context}

                        QUESTION: {question}

                        ANSWER:
                        """
                    )
                    try:
                        response = self.llm.generate(prompt, max_tokens=220).strip()
                        if response:
                            return response
                    except Exception:
                        pass

                return context

            if summary:
                if self.llm:
                    prompt = dedent(
                        f"""
                        You are an assistant for Gyro IT Solutions.
                        Respond to the user using the provided summary.

                        SUMMARY: {summary}
                        QUESTION: {question}

                        ANSWER:
                        """
                    )
                    try:
                        response = self.llm.generate(prompt, max_tokens=120).strip()
                        if response:
                            return response
                    except Exception:
                        pass
                return summary

        results = self.vector_db.search(question)
        results = self._filter_results(results)
        if not results:
            return "No relevant data found."

        context = "\n".join(result.payload["text"] for result in results)
        if not self.llm:
            return self._fallback_response(question, context)

        prompt = dedent(
            f"""
            You are an assistant for Gyro IT Solutions.

            CONTEXT:
            {context}

            QUESTION: {question}

            ANSWER:
            """
        )
        response = self.llm.generate(prompt, max_tokens=220)
        return response.strip()

    @staticmethod
    def _fallback_response(question: str, context: str) -> str:
        return dedent(
            f"""
            Based on the available context we know the following:

            {context}

            A precise answer to "{question}" is not available because the local
            language model could not be loaded. Please install GPT4All to obtain
            fluent responses.
            """
        ).strip()

    @staticmethod
    def _filter_results(results):
        threshold = getattr(HybridConfig, "VECTOR_SCORE_THRESHOLD", 0.0)
        filtered = []
        for result in results or []:
            score = getattr(result, "score", None)
            if score is None:
                continue
            try:
                numeric_score = float(score)
            except (TypeError, ValueError):
                continue
            if numeric_score >= threshold:
                filtered.append(result)
        return filtered


def main() -> None:
    print("=" * 80)
    print("GYRO HYBRID CHATBOT (QDRANT + MYSQL + GPT4ALL)")
    print("=" * 80)
    bot = HybridChatbot()

    try:
        while True:
            question = input("\nYou: ").strip()
            if question.lower() in {"exit", "quit"}:
                print("Goodbye!")
                break
            start = perf_counter()
            answer = bot.answer(question)
            elapsed = perf_counter() - start
            print(answer)
            print(f"(response time: {elapsed:.2f}s)")
    except KeyboardInterrupt:
        print("\nSession interrupted. Goodbye!")


if __name__ == "__main__":
    main()
