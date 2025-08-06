import json
import traceback
from agents.agent_initializer import create_agent
from utils.schema_utils import fetch_schema_details
from tools.generate_tech_summary_tool import generate_tech_summary
from langchain_core.chat_history import InMemoryChatMessageHistory
from agents.llm_config import llm
from chunckRetriever.utils.Loggings import logging_info, logging_error

class AIAgentOrchestrator:
    def __init__(self, verbose: bool = True):
        try:
            self.agent = create_agent(verbose=False)
            logging_info("Agent successfully initialized.")
        except Exception as e:
            logging_error("Failed to initialize agent.")
            raise Exception("Failed to initialize agent.") from e

    def run(self, user_prompt: str, chat_history: str, chat_history_obj: InMemoryChatMessageHistory, session_id, add_message_to_history_file):
        try:
            logging_info("Starting orchestration run.")
            final_prompt = None
            logging_info(f"Received user prompt: {user_prompt}")

            # if len(chat_history) == 0:
            #     # print("\n[STEP 1] Generating Execution Plan...")
            #     plan = self._generate_plan(user_prompt)
            # else:
            # print("Chat History: ", chat_history)
            # contextual_prompt = f"""
            #                 You are an expert conversation analyst. Analyze the chat history and current question to determine if this is a follow-up question that requires context from previous conversation.
            #
            #                 Chat History:
            #                 {chat_history}
            #
            #                 Current Question: {user_prompt}
            #
            #                 Task:
            #                 1. Determine if the current question is a follow-up that references or builds upon the previous conversation
            #                 2. If it's a follow-up, generate an enhanced, self-contained prompt that includes necessary context from the chat history
            #                 3. If it's NOT a follow-up (completely new topic), just return the original question
            #
            #                 Rules:
            #                 - A follow-up question typically uses pronouns (it, that, this, they), refers to previous topics, or asks for clarification/expansion
            #                 - The enhanced prompt should be clear and complete, incorporating relevant context
            #                 - Keep the user's original intent intact
            #                 - If unsure, treat it as a follow-up to be safe
            #
            #                 Return ONLY the final prompt to use (either original or enhanced), no explanations or analysis.
            #                 """
            # contextual_prompt = f"""
            # You are an expert conversation analyst. Your task is to determine whether the user's current question depends on earlier parts of the conversation and, if so, generate a complete and contextually rich prompt.
            #
            # Chat History (from oldest to most recent):
            # {chat_history}
            #
            # Current Question:
            # {user_prompt}
            #
            # Instructions:
            # 1. Read the chat history in chronological order (oldest to newest).
            # 2. Identify all **consecutive** messages that are relevant to the current question, starting from the most recent and moving backward — include as many as needed, but stop if relevance breaks.
            # 3. Use those relevant messages to construct an enhanced, self-contained prompt that includes all necessary context and preserves the user’s original intent.
            # 4. If no prior messages are relevant (i.e., the question is a new topic), return the original user question.
            #
            # Rules:
            # - Relevance is determined by whether the current question refers back to previous concepts, entities, or uses pronouns (like "this", "that", "it", etc.).
            # - Only include **sequential** relevant messages (do not skip earlier context if it's required for coherence).
            # - Ensure the final prompt is clear and complete on its own.
            # - If unsure whether context is needed, assume it is — better to include than omit.
            #
            # Output:
            # Return ONLY the final prompt to use (enhanced or original). Do not explain or describe anything.
            # """
            contextual_prompt = f"""
                    You are an expert conversation analyst. Your task is to determine whether the user's current question depends on earlier parts of the conversation and, if so, generate a complete and contextually rich prompt.

                    Chat History (from oldest to most recent):
                    {chat_history}

                    Current Question:
                    {user_prompt}

                    Instructions:
                    1. Read the chat history in chronological order (oldest to newest).
                    2. Identify the most recent block of **consecutive** messages that are relevant to the current question by moving backward from the most recent, but stop if relevance breaks.
                    3. Use that relevant context block to construct an enhanced, self-contained prompt that includes all necessary context and preserves the user’s original intent.
                    4. If no prior messages are relevant (i.e., the question is a new topic), return the original user question.

                    Rules:
                    Relevance is determined by whether the current question refers back to previous concepts, entities, or uses pronouns (like "this", "that", "it", etc.).
                    Only include **sequential** relevant messages (do not skip earlier context if it's required for coherence).
                    Prefer the most recent relevant block when context conflicts (e.g., same entity discussed multiple times).
                    Ensure the final prompt is clear and complete on its own.
                    If unsure whether context is needed, assume it is — better to include than omit.

                    Output:
                    Return ONLY the final prompt to use (enhanced or original). Do not explain or describe anything.
                    If chat history is empty , just return the original user prompt.
                    """

            response = llm.invoke(contextual_prompt)
            final_prompt = getattr(response, "content", str(response))

            add_message_to_history_file(session_id, "assistant", final_prompt)
            logging_info(f"Final prompt generated: {final_prompt}")

            plan = self._generate_plan(final_prompt)
            logging_info(f"Execution plan generated: {json.dumps(plan, indent=2)}")

            if plan['steps'][0]['action'] == 'error':
                return {"message": "Not a Valid Input!!"}

            results, vector_results = self._execute_plan(plan, user_prompt, chat_history_obj)
            summary = self._generate_summary({"sql_result": results, "vector_result": vector_results}, final_prompt)

            if summary:
                chat_history_obj.add_ai_message(str(summary))

            logging_info("Run completed successfully.")
            return {
                "query": user_prompt,
                "plan": plan,
                "results": results,
                "final_prompt": final_prompt if final_prompt else user_prompt,
                "summary": summary
            }

        except Exception as e:
            logging_error("Error while orchestration run.")
            raise RuntimeError("Error while orchestration run.") from e

    def _generate_plan(self, user_prompt: str) -> dict:
        try:
            logging_info("Generating execution plan.")
            plan = self.agent.invoke(f"Use generate_execution_plan tool for: {user_prompt}")

            if isinstance(plan, str):
                plan = json.loads(plan)

            if 'error' in plan['output']:
                raise Exception(plan['output']['error'])

            plan = plan['output']

            if not any(step["db_type"] == "vector" for step in plan["steps"]):
                plan["steps"].append({
                    "step_number": len(plan["steps"]) + 1,
                    "action": "Perform Vespa vector search",
                    "db_type": "vector",
                    "query": ""
                })
            return plan
        except Exception as e:
            logging_error("Failed to generate execution plan.")
            raise RuntimeError("Failed to generate execution plan.") from e

    def _generate_summary(self, results: dict, user_prompt: str) -> dict:
        try:
            logging_info("Generating technical summary.")
            execution_context = {
                "Question": user_prompt,
                "Chunks": []
            }

            for step_result in results['sql_result']:
                if isinstance(step_result, dict):
                    execution_context["Chunks"].append({
                        "StepNumber": step_result.get("step_number"),
                        "DatabaseType": step_result.get("db_type"),
                        "Query": step_result.get("query", ""),
                        "Result": step_result.get("result"),
                        "CaseIDs": step_result.get("case_ids", [])
                    })

            execution_context['Chunks'] += results['vector_result']
            summary = generate_tech_summary({"json_input": execution_context})
            logging_info("Summary successfully generated.")
            return summary
        except Exception as e:
            logging_error("Failed to generate summary.")
            raise RuntimeError({ "Failed to generate summary.",str(e)}) from e

    def _execute_plan(self, plan: dict, user_prompt: str, chat_history_obj: InMemoryChatMessageHistory):
        try:
            logging_info("Executing plan steps.")
            results = []
            case_ids = None
            vector_results = []

            for step in plan["steps"]:
                step_result = {
                    "step_number": step["step_number"],
                    "db_type": step['db_type'],
                    "action": step["action"],
                    "query": step.get("query", ""),
                    "result": None,
                    "case_ids": None
                }

                if step["db_type"] == "sql":
                    result, case_ids = self._execute_sql_step(step["query"])
                    step_result["result"] = result
                    step_result["case_ids"] = case_ids

                elif step["db_type"] == "vector":
                    result = self._execute_vector_step(step["query"], user_prompt, case_ids)
                    chat_history_obj.add_ai_message(f"Action to be performed: {step['action']}")
                    chat_history_obj.add_ai_message(f"Generated Query: {step['query']}")

                    if result and isinstance(result, dict) and 'results' in result:
                        result = result['results']

                    if result and isinstance(result, list) and "text_embedding" in result[0]:
                        result = [{k: v for k, v in item.items() if k != "text_embedding"} for item in result]
                        vector_results += result

                    step_result["result"] = result
                else:
                    raise ValueError(f"Unknown db_type: {step['db_type']}")

                results.append(step_result)

            logging_info("Plan steps executed successfully.")
            return results, vector_results

        except Exception as e:
            logging_error("Error during plan execution.")
            raise RuntimeError({ "Error during plan execution.",str(e)}) from e

    def _execute_sql_step(self, query: str):
        try:
            logging_info(f"Executing SQL query: {query}")
            response = self.agent.invoke(f"Use run_sql_query tool for: {query}")
            result = response["output"]
            case_ids = None
            if isinstance(result, dict):
                rows = result.get("rows") or result.get("records") or []
                case_ids = [str(r.get("CaseNumber")) for r in rows if r.get("CaseNumber")]
            return result, case_ids
        except Exception as e:
            logging_error("SQL execution failed.")
            raise RuntimeError({ "SQL execution failed.",str(e)}) from e

    def _execute_vector_step(self, query: str, user_prompt: str, case_ids: list):
        try:
            logging_info("Executing vector query.")
            vespa_schema = "bge"
            vespa_query_field = "query_embedding_bge"
            base_yql = f"select * from sources {vespa_schema} where ([{{targetHits:10}}]nearestNeighbor(text_embedding, {vespa_query_field}));"

            if case_ids:
                ids_filter = " OR ".join([f"case_id contains '{cid}'" for cid in case_ids])
                filtered_yql = base_yql.replace("where (", f"where ({ids_filter}) AND (")
            else:
                filtered_yql = base_yql

            response = self.agent.invoke(f"Use run_vector_query tool for: {filtered_yql}||||{user_prompt}, strictly return the result alone without any wrapping.")
            return response["output"]
        except Exception as e:
            logging_error("Vector query execution failed.")
            raise RuntimeError({ "Vector query execution failed.",str(e)}) from e