import json, re
from langchain.tools import tool
from langchain.schema import SystemMessage, HumanMessage
from langchain_core.chat_history import InMemoryChatMessageHistory
from langchain_core.messages import AIMessage

from utils.schema_utils import fetch_schema_details
from agents.llm_config import llm  # Reuse LLM instance
from utils.Loggings import logging_error,logging_info

def get_or_create_chat_history(chat_histories: dict, session_id: str) -> InMemoryChatMessageHistory:
    """
    Get existing InMemoryChatMessageHistory for session or create a new one.
    """
    if session_id not in chat_histories:
        chat_histories[session_id] = InMemoryChatMessageHistory()
    return chat_histories[session_id]


def format_chat_history_as_string(chat_history: InMemoryChatMessageHistory) -> str:
    """
    Convert InMemoryChatMessageHistory to formatted string for the agent.
    """
    if not chat_history.messages:
        return ""

    formatted_parts = []
    for message in chat_history.messages:
        if isinstance(message, HumanMessage):
            formatted_parts.append(f"User: {message.content}")
        elif isinstance(message, AIMessage):
            formatted_parts.append(f"Assistant: {message.content}")

    print(f"Formatted PArts: {formatted_parts}")

    return "\n".join(formatted_parts)


def convert_chat_history_to_dict_list(chat_history: InMemoryChatMessageHistory) -> list:
    """
    Convert InMemoryChatMessageHistory to list of dictionaries for JSON response.
    """
    messages = []
    for message in chat_history.messages:
        if isinstance(message, HumanMessage):
            messages.append({
                'type': 'user',
                'content': message.content
            })
        elif isinstance(message, AIMessage):
            messages.append({
                'type': 'assistant',
                'content': message.content
            })
    return messages

@tool("generate_execution_plan", return_direct=True)
def generate_execution_plan(user_prompt: str):
    """Generates an execution plan including SQL or Vespa vector queries."""
    try:
        logging_info("Fetching schema details")
        sql_schema, vespa_schema = fetch_schema_details()

        system_instruction = f"""
                You are an expert AI query planner capable of reasoning over both SQL databases and Vespa vector search systems. Your goal is to analyze the user's input, understand their intent, and return a multi-step JSON execution plan using the provided schemas.

                ### SQL DATABASE SCHEMA ###
                {sql_schema}

                ### VESPA DOCUMENT SCHEMA ###
                {json.dumps(vespa_schema, indent=2)}

                ## CAPABILITIES ##
                - Understand natural language user questions and convert them into logical, executable steps.
                - Identify whether information should be fetched using traditional SQL or vector-based Vespa search.
                - Utilize metadata filters (e.g., case status, creation date) via SQL.
                - Perform semantic search using Vespa when the query is abstract, descriptive, or conceptual.

                ## SQL RULES ##
                1. Use the full SQL schema. You may use any available table(s) and column(s), and you can perform joins where necessary.
                2. Ensure SQL queries are syntactically and semantically valid (SQL Server dialect unless specified).
                3. Use GROUP BY when mixing aggregate functions (e.g., COUNT, SUM) with non-aggregated columns.
                4. Use WHERE clauses thoughtfully to filter data based on user input.
                5. Use JOINs where required to relate data across multiple tables.
                6. Always ensure SELECT columns are relevant to the user question and query goal.

                ## VESPA RULES ##
                1. Use the Vespa schema to build valid YQL queries.
                2. Use vector search when the question is semantic (e.g., “cases involving retaliation”).
                3. If prior SQL steps retrieved relevant `case_id`s, apply them as filters in the Vespa YQL.
                4. Use ranking profiles and vector fields as defined in the Vespa schema.

                ## EXECUTION PLAN FORMAT ##
                Return a JSON with the following structure:
                {{
                  "steps": [
                    {{
                      "step_number": 1,
                      "action": "brief description of the step",
                      "db_type": "sql" | "vector",
                      "query": "SQL query or Vespa YQL payload"
                    }}
                  ]
                }}

                ## ERROR HANDLING ##
                - If the user input is meaningless, ambiguous, or too vague (e.g., “123”, “hi”, “a”), respond with:
                  {{
                    "error": "Invalid input: could not generate a meaningful execution plan."
                  }}

                ## VESPA QUERY FORMAT EXAMPLE ##
                {{
                  "yql": "select * from sources * where ({{\"targetHits\":10}})nearestNeighbor({{VECTOR_FIELD}}, q_embedding);",
                  "input.query(q_embedding)": "embed('text to embed and search')",
                  "hits": 10
                }}

                ## WORKFLOW STRATEGY ##
                1. If the user query contains identifiable filters (e.g., specific statuses, case names, or date ranges), begin with an SQL step to retrieve relevant IDs or context.
                2. If the question is abstract or knowledge-based, use Vespa directly.
                3. Combine SQL and Vespa steps when appropriate—use SQL for filtering and Vespa for deeper search.
                4. Optimize the plan for relevance, performance, and clarity.

                Be concise but intelligent in each step’s purpose. Think like a database architect and AI researcher combined.
                """

        logging_info("Calling LLM to generate execution plan")
        response = llm.invoke([
            SystemMessage(content=system_instruction),
            HumanMessage(content=user_prompt)
        ])

        content = response.content.strip()
        logging_info(f"LLM raw response: {content[:150]}...")  # Optional: truncate for readability

        if content.startswith("```"):
            content = content.strip("`")
            if content.lower().startswith("json"):
                content = content[4:].strip()

        try:
            parsed_output = json.loads(content)
            logging_info("Successfully parsed JSON response")
            return parsed_output
        except json.JSONDecodeError:
            logging_info("Direct JSON parse failed, trying regex fallback")
            json_match = re.search(r"\{.*\}", content, re.DOTALL)
            if json_match:
                parsed_output = json.loads(json_match.group(0))
                logging_info("Parsed JSON using regex fallback")
                return parsed_output
            else:
                logging_error(f"Could not parse JSON: {content}")
                raise ValueError("Invalid JSON format returned from LLM.")

    except Exception as e:
        logging_error()
        return {
            "error": f"An unexpected error occurred: {str(e)}"
        }