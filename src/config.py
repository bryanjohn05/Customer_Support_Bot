import os
from dotenv import load_dotenv
from langchain_openai import AzureChatOpenAI, AzureOpenAIEmbeddings
from pinecone import Pinecone


# Load environment variables
load_dotenv()


def get_azure_llm():
    """Returns the Azure Chat Model"""
    return AzureChatOpenAI(
        api_key=os.getenv("AZURE_OPENAI_API_KEY"),
        azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
        api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
        azure_deployment=os.getenv("AZURE_DEPLOYMENT_NAME"),
        model="gpt-4.1",
        temperature=0,
    )


def get_embeddings():
    """Returns the Azure Embedding Model"""
    return AzureOpenAIEmbeddings(
        api_key=os.getenv("AZURE_OPENAI_API_KEY"),
        azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
        api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
        azure_deployment=os.getenv("AZURE_EMBEDDING_DEPLOYMENT"),
    )


def get_pinecone_index():
    pc = Pinecone(
        api_key=os.getenv("PINECONE_API_KEY")
    )
    return pc.Index(os.getenv("PINECONE_INDEX_NAME"))
