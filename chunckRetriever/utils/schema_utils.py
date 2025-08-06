from langchain_community.utilities import SQLDatabase


def fetch_schema_details():
    """Fetch database schema (SQL + Vector DB details)."""
    db = SQLDatabase.from_uri(
        "mssql+pyodbc://dbadmin:dbadmin123!@ec2-13-127-237-160.ap-south-1.compute.amazonaws.com/GA_Dev?driver=ODBC+Driver+17+for+SQL+Server"
    )
    sql_schema = db.get_table_info()
    vespa_schema = {
        "schema": {
            "name": "bge",
            "document": {
                "name": "bge",
                "fields": [
                    {
                        "name": "id",
                        "type": "int",
                        "indexing": ["attribute", "summary"]
                    },
                    {
                        "name": "document_id",
                        "type": "int",
                        "indexing": ["attribute", "summary"]
                    },
                    {
                        "name": "document_name",
                        "type": "string",
                        "indexing": ["index", "summary"]
                    },
                    {
                        "name": "raw_text",
                        "type": "string",
                        "indexing": ["index", "summary"]
                    },
                    {
                        "name": "text_embedding",
                        "type": "tensor<float>(x[768])",
                        "indexing": ["attribute", "summary"],
                        "attribute": {
                            "distance-metric": "angular"
                        }
                    },
                    {
                        "name": "case_id",
                        "type": "string",
                        "indexing": ["index", "summary"]
                    },
                    {
                        "name": "case_type",
                        "type": "string",
                        "indexing": ["index", "summary"]
                    },
                    {
                        "name": "case_name",
                        "type": "string",
                        "indexing": ["index", "summary"]
                    }
                ]
            },
            "fieldset": {
                "name": "default",
                "fields": ["id", "raw_text"]
            },
            "rank-profile": {
                "name": "cosine_similarity",
                "inputs": {
                    "query(query_embedding_bge)": "tensor<float>(x[768])"
                },
                "first-phase": {
                    "expression": "closeness(field, text_embedding)"
                }
            }
        }
    }
    return sql_schema, vespa_schema
