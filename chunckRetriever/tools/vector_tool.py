from langchain.tools import tool
from utils.database_client import database_api_client

@tool("run_vector_query", return_direct=True)
def run_vector_query(input: str):
    """
    Runs vector query using Vespa YQL.
    Input format: "yql_query_string||||original_user_prompt"
    """
    try:
        yql, user_prompt = input.split("||||")
        return database_api_client.execute_vector_search(yql, user_prompt)
    except Exception as e:
        raise RuntimeError(f" Vector Query execution failed: {e}")
