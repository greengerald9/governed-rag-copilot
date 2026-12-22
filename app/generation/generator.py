import os
from openai import AzureOpenAI
from app.models.schemas import Citation

SYSTEM_PROMPT = (
    "You are a strictly non-clinical performance protocol assistant. "
    "Answer the user's question using ONLY the provided protocol excerpts. "
    "Cite the exact [chunk_id] after each claim. "
    "If the excerpts do not contain the answer, say so plainly. "
    "Never diagnose, prescribe, or give medical advice."
)


class LocalGroundedGenerator:
    def generate(self, question: str, citations: list[Citation]) -> str:
        lines = ["Based on the retrieved performance protocols:"]
        for c in citations:
            lines.append(f"- {c.excerpt} [{c.chunk_id}]")
        return "\n".join(lines)


class AzureOpenAIGenerator:
    def __init__(
        self,
        endpoint: str,
        api_key: str,
        deployment: str,
        api_version: str = "2024-10-21",
    ) -> None:
        self.deployment = deployment
        self.client = AzureOpenAI(
            azure_endpoint=endpoint,
            api_key=api_key,
            api_version=api_version,
        )

    def generate(self, question: str, citations: list[Citation]) -> str:
        context = "\n\n".join(
            f"[{c.chunk_id}] ({c.source_file} — {c.section})\n{c.excerpt}"
            for c in citations
        )
        response = self.client.chat.completions.create(
            model=self.deployment,
            temperature=0.0,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"Question: {question}\n\nProtocol excerpts:\n{context}",
                },
            ],
        )
        return (response.choices[0].message.content or "").strip()


def get_generator():
    endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
    api_key = os.getenv("AZURE_OPENAI_API_KEY")
    deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4o-mini")
    if endpoint and api_key:
        return AzureOpenAIGenerator(
            endpoint=endpoint,
            api_key=api_key,
            deployment=deployment,
        )
    return LocalGroundedGenerator()
