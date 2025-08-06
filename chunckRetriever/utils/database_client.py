from abc import ABC, abstractmethod
import os
import requests
from langchain_community.utilities import SQLDatabase
from sqlalchemy import text
from sentence_transformers import SentenceTransformer
from typing import Dict, List, Any


# Configuration classes (previously in settings.py)
class SqlConfig:
    def __init__(self):
        self.username = os.environ.get('DB_USERNAME', '')
        self.password = os.environ.get('DB_PASSWORD', '')
        self.server = os.environ.get('DB_SERVER', '')
        self.database = os.environ.get('DB_NAME', '')
        self.driver = os.environ.get('DB_DRIVER', '')
        self.type = os.environ.get('DB_TYPE', '')


class VectorDBConfig:
    def __init__(self):
        self.schema = os.environ.get('VESPA_SCHEMA', '')
        self.endpoint = os.environ.get('VESPA_ENDPOINT', '')
        self.query_field = os.environ.get('VESPA_QUERY_FIELD', '')
        self.type = os.environ.get('VECTOR_DB_TYPE', '')


sql_config = SqlConfig()
vector_db_config = VectorDBConfig()

# Initialize embedding model
embedding_model = SentenceTransformer("BAAI/bge-base-en-v1.5")

# Database search implementations (previously in main.py)
import urllib

class MySqlSearch:
    def __init__(self):
        raw_conn_str = (
            f"DRIVER={sql_config.driver};"
            f"SERVER={sql_config.server};"
            f"DATABASE={sql_config.database};"
            f"UID={sql_config.username};"
            f"PWD={sql_config.password}"
        )

        encoded_conn_str = urllib.parse.quote_plus(raw_conn_str)

        self.connection_uri = f"mssql+pyodbc:///?odbc_connect={encoded_conn_str}"
        self.db = SQLDatabase.from_uri(self.connection_uri)


    def search(self, query: str) -> Dict[str, Any]:
        try:
            with self.db._engine.connect() as conn:
                result = conn.execute(text(query))
                rows = result.fetchall()
                columns = result.keys()
            dict_rows = [dict(zip(columns, row)) for row in rows]
            return {"columns": list(columns), "rows": dict_rows}
        except Exception as e:
            return {"columns": [], "rows": [{"error": f"Failed SQL Execution: {str(e)}"}]}


class VespaSearch:
    def __init__(self):
        self.endpoint = vector_db_config.endpoint

    def _get_embedding(self, query: str) -> List[float]:
        return embedding_model.encode(query).tolist()

    def search(self, query: str, user_question: str) -> List[Dict[str, Any]]:
        vector = self._get_embedding(user_question)
        payload = {
            "yql": f"{query}",
            "ranking.profile": "cosine_similarity",
            "input.query(query_embedding_bge)": vector,
            "hits": 10,
        }
        try:
            r = requests.post(self.endpoint, json=payload)
            r.raise_for_status()
            data = r.json()
            return [hit["fields"] for hit in data.get("root", {}).get("children", [])]
        except Exception as e:
            return [{"error": f"Vespa Search Failed: {str(e)}"}]


# Results processor (previously in main.py)
class SearchResultsProcessor:
    @staticmethod
    def filter_vespa_by_sql_case_info(sql_results: Dict[str, Any], vespa_results: List[Dict[str, Any]]) -> List[
        Dict[str, Any]]:
        rows = sql_results.get("rows", [])

        if len(rows) == 1 and isinstance(rows[0], dict) and "error" in rows[0]:
            # print("SQL Error detected, skipping filtering...")
            return vespa_results

        case_ids = set()
        case_names = set()
        case_types = set()

        for row in rows:
            case_name = row.get("CaseName")
            if case_name:
                case_names.add(case_name.strip().lower())

            case_number = row.get("CaseNumber") or row.get("CaseID") or row.get("Case")
            if case_number:
                case_ids.add(case_number.strip().lower())

            case_type = row.get("CaseType")
            if case_type:
                case_types.add(case_type.strip().lower())

        return [
            doc for doc in vespa_results
            if (doc.get("case_id", "").strip().lower() in case_ids or
                doc.get("case_name", "").strip().lower() in case_names or
                doc.get("case_type", "").strip().lower() in case_types)
        ]


class DatabaseClient:
    """Handles all database operations locally without API calls"""

    def __init__(self):
        self.sql_searcher = MySqlSearch()
        self.vector_searcher = VespaSearch()
        self.results_processor = SearchResultsProcessor()

    def execute_sql_search(self, query: str) -> Dict[str, Any]:
        """Execute SQL query directly"""
        if not query:
            return {"columns": [], "rows": [{"error": "query parameter missing or empty"}]}
        return self.sql_searcher.search(query)

    def execute_vector_search(self, query: str, user_question: str) -> Dict[str, Any]:
        """Execute vector search directly"""
        if not query:
            return {"error": "query parameter missing or empty"}
        if not user_question:
            return {"error": "user_question parameter missing or empty"}
        results = self.vector_searcher.search(query, user_question)
        return {"results": results}

    def execute_combined_search(self, sql_query: str, vector_query: str, user_question: str) -> Dict[str, Any]:
        """Execute both searches and filter results"""
        sql_results = self.execute_sql_search(sql_query)
        vector_results = self.execute_vector_search(vector_query, user_question)

        if "results" in vector_results:
            filtered_results = self.results_processor.filter_vespa_by_sql_case_info(
                sql_results,
                vector_results["results"]
            )
            return {
                "sql_results": sql_results,
                "vector_results": filtered_results
            }
        return {
            "sql_results": sql_results,
            "vector_results": vector_results
        }


# Global instance for convenience
database_api_client = DatabaseClient()