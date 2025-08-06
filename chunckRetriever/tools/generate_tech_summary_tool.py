from langchain.schema import HumanMessage
import json
from agents.llm_config import llm
from langchain.tools import tool
from tools.config import config

from chunckRetriever.utils.Loggings import logging_info, logging_error

config_path = r".\config.json"
template_path = config_path

def llm_service(messages):
    try:
        logging_info("Calling AzureChatOpenAI LLM with message length: %d", len(messages))

        # Convert dict-based messages to LangChain message objects
        chat_messages = []
        for msg in messages:
            role = msg.get("role")
            content = msg.get("content")
            if role == "user":
                chat_messages.append(HumanMessage(content=content))
            else:
                logging_info("Unsupported role '%s' encountered; skipping message.", role)

        # Call LLM
        response = llm.invoke(chat_messages)

        # print("LLM service returned a response.")
        return response.content if response else None

    except Exception as e:
        logging_error("Error during LLM service call in summarising")
        raise Exception(f"Error during LLM service call in summarising") from e


def load_json_config(config_path='config.json'):
    try:
        # print("Loading config from: %s", config_path)
        with open(config_path, 'r') as f:
            return json.load(f)
    except Exception as e:
        logging_error("Error loading JSON config")
        raise


def load_prompt_config(config_path='config.json', mode='DefaultConfig'):
    try:
        # config_data = load_json_config(config_path)
        config_data = config
        if mode not in config_data:
            # print("Mode '%s' not found in config. Falling back to 'DefaultConfig'.", mode)
            mode = 'DefaultConfig'

        role = config_data[mode].get("Role", config_data["DefaultConfig"]["Role"])
        guidelines = config_data[mode].get("Guidelines", config_data["DefaultConfig"]["Guidelines"])
        return role, guidelines
    except Exception as e:
        logging_error("Error loading prompt config")
        raise


def build_prompt(role: str, guidelines: list, chunks: list, question: str, format_instruction: str,
                 template_path='config.json'):
    try:
        logging_info("Building final prompt using template: %s", template_path)
        # template_data = load_json_config(template_path)

        template_data = config
        base_template = template_data["base_template"]

        chunks_str = chunks
        guidelines_str = '\n- '.join(guidelines)

        prompt = base_template.format(
            role=role.strip(),
            chunks=chunks_str,
            question=question.strip(),
            guidelines=guidelines_str.strip(),
            format_instruction=format_instruction.strip()
        )

        logging_info("Prompt successfully built for summary generation.")
        return prompt
    except Exception as e:
        logging_error("Error formatting the final prompt")
        raise

@tool("generate_tech_summary", return_direct=True)
def generate_tech_summary(json_input: dict) -> str:
    """Generate a technical summary based on question and document chunks."""
    try:
        logging_info("Starting tech summary generation.")

        data = json_input

        # Validate required fields
        if 'Question' not in data:
            logging_error("Missing 'Question' key in input.")
            return json.dumps({"error": "Missing 'Question' key in input"})

        if 'Chunks' not in data or not isinstance(data['Chunks'], list) or len(data['Chunks']) == 0:
            logging_error("'Chunks' must be a non-empty list.")
            return json.dumps({"error": "'Chunks' must be a non-empty list"})

        question = data['Question']
        chunks = data['Chunks']

        mode = data.get("mode", "DefaultConfig")
        role, guidelines = load_prompt_config(config_path, mode)

        format_instruction = '''Respond only with the JSON object, without adding ```json or any code block formatting.:
                {
                    "Topic": "<topic>",
                    "Insight": "<insight>",
                    "Conclusion": "<conclusion>"
                }'''

        prompt = build_prompt(role, guidelines, chunks, question, format_instruction, template_path)
        logging_info("Built prompt: %s", prompt)

        llm_messages = [{"role": "user", "content": prompt}]
        summary_raw = llm_service(llm_messages)

        logging_info("Raw LLM response: %s", summary_raw)

        try:
            summary_dict = json.loads(summary_raw)
        except json.JSONDecodeError:
            logging_info("LLM response is not valid JSON. Returning as plain string.")
            return json.dumps({"summary": summary_raw})

        return json.dumps(summary_dict)

    except Exception as e:
        return json.dumps({"error": f"An internal error occurred: {str(e)}"})