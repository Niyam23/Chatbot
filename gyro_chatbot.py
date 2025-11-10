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
        print(f"🧠 MySQL Retriever received query: {question}")

        mysql_data = self.sql_db.query(question)

        if mysql_data:
            response_text = None
            if isinstance(mysql_data, dict):
                response_text = mysql_data.get("summary")
                if not response_text:
                    rows = mysql_data.get("rows") or []
                    if rows:
                        formatted_rows = []
                        for row in rows[:10]:
                            formatted_rows.append(
                                ", ".join(f"{key}: {value}" for key, value in row.items())
                            )
                        visible = len(formatted_rows)
                        total = len(rows)
                        context_parts = formatted_rows
                        if total > visible:
                            context_parts.append(f"(showing {visible} of {total} rows)")
                        response_text = "\n".join(context_parts)

            if not response_text:
                response_text = "No matching data found."

            print("✅ Staff table handled automatically.")
            return {"summary": response_text}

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

            if isinstance(answer, dict):
                summary = answer.get("summary")
                if summary:
                    print(summary)
                else:
                    print(answer)
            elif answer:
                print(answer)
            else:
                print("No response generated.")

            print(f"(response time: {elapsed:.2f}s)")
    except KeyboardInterrupt:
        print("\nSession interrupted. Goodbye!")


if __name__ == "__main__":
    main()
