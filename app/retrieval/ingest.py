import os
from pathlib import Path
from dotenv import load_dotenv
from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    SearchFieldDataType,
    SearchIndex,
    SearchableField,
    SimpleField,
)
from app.retrieval.chunker import load_all_chunks

load_dotenv()


def ensure_index(endpoint: str, api_key: str, index_name: str) -> None:
    index_client = SearchIndexClient(endpoint=endpoint, credential=AzureKeyCredential(api_key))
    fields = [
        SimpleField(name="chunk_id", type=SearchFieldDataType.String, key=True),
        SimpleField(name="source_file", type=SearchFieldDataType.String, filterable=True),
        SearchableField(name="section", type=SearchFieldDataType.String),
        SearchableField(name="content", type=SearchFieldDataType.String),
    ]
    index = SearchIndex(name=index_name, fields=fields)
    index_client.create_or_update_index(index)


def upload_protocol_chunks(docs_dir: Path = Path("docs")) -> int:
    endpoint = os.environ["AZURE_SEARCH_ENDPOINT"]
    api_key = os.environ["AZURE_SEARCH_API_KEY"]
    index_name = os.getenv("AZURE_SEARCH_INDEX", "protocol-chunks")

    ensure_index(endpoint, api_key, index_name)
    chunks = load_all_chunks(docs_dir)
    docs = [c.model_dump() for c in chunks]

    client = SearchClient(
        endpoint=endpoint,
        index_name=index_name,
        credential=AzureKeyCredential(api_key),
    )
    client.upload_documents(documents=docs)
    return len(docs)


if __name__ == "__main__":
    count = upload_protocol_chunks()
    print(f"Uploaded {count} protocol chunks to Azure AI Search.")
