from langchain.agents import initialize_agent, AgentType
from tools.sql_tool import run_sql_query
from tools.vector_tool import run_vector_query
from tools.execution_plan_tool import generate_execution_plan
from tools.generate_tech_summary_tool import generate_tech_summary
from agents.llm_config import llm
from chunckRetriever.utils.Loggings import *
def create_agent(verbose: bool = False):
    try:
        tools = [generate_tech_summary, generate_execution_plan, run_sql_query, run_vector_query]
        return initialize_agent(
            tools=tools,
            llm=llm,
            agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
            verbose=False,
            handle_parsing_errors=True
        )
    except Exception as e:
        logging_error(f'Exception while Agent creation: {e}')
        raise
