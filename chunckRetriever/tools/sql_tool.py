from langchain.tools import tool
from utils.database_client import database_api_client

@tool("run_sql_query", return_direct=True)
def run_sql_query(query: str):
    """Runs given SQL query."""
    try:
        return database_api_client.execute_sql_search(query)
    except Exception as e:
        raise RuntimeError(f"SQL query execution failed: {e}")
