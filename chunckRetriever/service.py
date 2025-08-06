from traceback import format_exception_only
from flask import Flask, jsonify, request
import uuid

from chunckRetriever.agents.agent_orchestrator import AIAgentOrchestrator
from main import *
import json
import traceback
import os
import threading
from datetime import datetime

app = Flask(__name__)

# Create a directory for chat history files
CHAT_HISTORY_DIR = "chat_histories"
if not os.path.exists(CHAT_HISTORY_DIR):
    os.makedirs(CHAT_HISTORY_DIR)

# Thread lock for file operations
file_lock = threading.Lock()


def get_chat_history_file_path(session_id):
    """Generate file path for session chat history"""
    return os.path.join(CHAT_HISTORY_DIR, f"{session_id}.txt")


def load_chat_history_from_file(session_id):
    """Load chat history from file, return empty list if file doesn't exist"""
    file_path = get_chat_history_file_path(session_id)

    with file_lock:
        try:
            if os.path.exists(file_path):
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read().strip()
                    if content:
                        return json.loads(content)
                    return []
            else:
                return []
        except (json.JSONDecodeError, IOError) as e:
            logging_error(f"Error loading chat history for session {session_id}: {e}")
            return []


def save_chat_history_to_file(session_id, chat_history_data):
    """Save chat history to file"""
    file_path = get_chat_history_file_path(session_id)

    with file_lock:
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(chat_history_data, f, ensure_ascii=False, indent=2)
            logging_info(f"Chat history saved for session: {session_id}")
        except IOError as e:
            logging_error(f"Error saving chat history for session {session_id}: {e}")


def extract_summary_from_assistant_response(response):
    """Extract only the summary from the assistant's complex response"""
    try:
        if isinstance(response, dict):
            # If response has a 'summary' field
            if 'summary' in response:
                summary = response['summary']
                # If summary is a JSON string, parse it and extract the Summary field
                if isinstance(summary, str) and summary.startswith('{'):
                    try:
                        summary_obj = json.loads(summary)
                        if 'Summary' in summary_obj:
                            return summary_obj['Summary']
                    except json.JSONDecodeError:
                        pass
                return summary
            # If response has query and summary fields (like in your example)
            elif 'query' in response and 'summary' in response:
                return response['summary']
        # If it's already a string, return as is
        elif isinstance(response, str):
            return response

        # Fallback: convert to string
        return str(response)
    except Exception as e:
        logging_error(f"Error extracting summary: {e}")
        return str(response)


def add_message_to_history_file(session_id, message_type, message_content):
    """Add a single message to the chat history file"""
    # Load existing history
    history = load_chat_history_from_file(session_id)

    # Process the content based on message type
    if message_type == "assistant":
        # Extract only the summary for assistant messages
        processed_content = extract_summary_from_assistant_response(message_content)
    else:
        # For user messages, keep as is
        processed_content = message_content

    # Add new message with timestamp
    new_message = {
        "type": message_type,  # "user" or "assistant"
        "content": processed_content,
        "timestamp": datetime.now().isoformat()
    }

    history.append(new_message)

    # Save updated history
    save_chat_history_to_file(session_id, history)

    return history


def convert_file_history_to_chat_object(session_id, file_history):
    """Convert file-based history to the chat history object format used by your system"""
    # Get or create chat history object (assuming this function exists in main.py)
    chat_history = get_or_create_chat_history({}, session_id)

    # Clear existing messages to avoid duplication
    if hasattr(chat_history, 'clear'):
        chat_history.clear()

    # Add messages from file to chat history object
    for message in file_history:
        try:
            content = message["content"]

            if message["type"] == "user":
                chat_history.add_user_message(content)
            elif message["type"] == "assistant":
                # Ensure content is a string for LangChain compatibility
                if isinstance(content, dict):
                    # Extract summary or convert to string
                    content = extract_summary_from_assistant_response(content)
                elif not isinstance(content, str):
                    content = str(content)

                chat_history.add_ai_message(content)
        except Exception as e:
            logging_error(f"Error processing message in chat history: {e}")
            logging_error(f"Message content: {message}")
            # Skip problematic messages and continue
            continue

    return chat_history


@app.errorhandler(Exception)
def handle_general_exception(e):
    """Catch all exceptions and return JSON."""
    return jsonify({
        "code": 500,
        "name": type(e).__name__,
        "description": str(e),
        "traceback": traceback.format_exc()
    }), 500

@app.before_request
def before_request():
    logging_info(f"Incoming request: {request.method} {request.path}")

@app.route('/api/v1/summarize', methods=['POST'])
def vector_search_endpoint():
    try:
        data = request.get_json()

        if 'question' not in data:
            return jsonify({"error": "No Question Provided.."})

        question = data['question']
        session_id = data.get('session_id')

        if not session_id:
            session_id = str(uuid.uuid4())
            logging_info(f"Generated new session ID: {session_id}")

        logging_info(f"Processing question for session: {session_id}")

        # Load chat history from file
        file_history = load_chat_history_from_file(session_id)
        logging_info(f"Loaded {len(file_history)} messages from file for session: {session_id}")

        # Clean the loaded history to ensure proper format
        if file_history:
            clean_existing_chat_history_file(session_id)
            file_history = load_chat_history_from_file(session_id)  # Reload after cleaning

        # Convert file history to chat history object
        chat_history = convert_file_history_to_chat_object(session_id, file_history)

        # Add current user message to file history
        updated_history = add_message_to_history_file(session_id, "user", question)

        # Convert chat history to string format for the agent
        chat_history_string = format_chat_history_as_string(chat_history)
        logging_info(f"Chat history string: {chat_history_string}")

        # Add current user message to chat history object for processing
        chat_history.add_user_message(question)

        # Process with AI agent
        ai_agent = AIAgentOrchestrator(verbose=True)
        output = ai_agent.run(question, chat_history_string, chat_history,session_id, add_message_to_history_file)

        # Add AI response to file history
        # add_message_to_history_file(session_id, "assistant", output)

        return jsonify({
            "summary": output,
            "session_id": session_id,
            "message_count": len(updated_history)
        })

    except Exception as e:
        logging_error(f"Error in vector_search_endpoint: {e}")
        logging_error(traceback.format_exc())
        raise


@app.route('/api/v1/chat-history/<session_id>', methods=['GET'])
def get_chat_history_endpoint(session_id):
    """Endpoint to retrieve chat history for a session"""
    try:
        history = load_chat_history_from_file(session_id)
        return jsonify({
            "session_id": session_id,
            "message_count": len(history),
            "history": history
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/v1/sessions', methods=['GET'])
def list_sessions_endpoint():
    """Endpoint to list all available sessions"""
    try:
        sessions = []
        if os.path.exists(CHAT_HISTORY_DIR):
            for filename in os.listdir(CHAT_HISTORY_DIR):
                if filename.endswith('.txt'):
                    session_id = filename[:-4]  # Remove .txt extension
                    file_path = os.path.join(CHAT_HISTORY_DIR, filename)

                    # Get file modification time
                    mod_time = os.path.getmtime(file_path)
                    mod_datetime = datetime.fromtimestamp(mod_time).isoformat()

                    # Get message count
                    history = load_chat_history_from_file(session_id)

                    sessions.append({
                        "session_id": session_id,
                        "message_count": len(history),
                        "last_modified": mod_datetime
                    })

        return jsonify({"sessions": sessions})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


def clean_existing_chat_history_file(session_id):
    """Clean existing chat history file to ensure proper format"""
    file_path = get_chat_history_file_path(session_id)

    if not os.path.exists(file_path):
        return

    try:
        # Load existing history
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            if not content:
                return

            history = json.loads(content)

        # Clean the history
        cleaned_history = []
        for message in history:
            if message["type"] == "assistant":
                # Extract summary for assistant messages
                cleaned_content = extract_summary_from_assistant_response(message["content"])
            else:
                # Keep user messages as is
                cleaned_content = message["content"]

            cleaned_message = {
                "type": message["type"],
                "content": cleaned_content,
                "timestamp": message.get("timestamp", datetime.now().isoformat())
            }
            cleaned_history.append(cleaned_message)

        # Save cleaned history
        save_chat_history_to_file(session_id, cleaned_history)
        logging_info(f"Cleaned chat history for session: {session_id}")

    except Exception as e:
        logging_error(f"Error cleaning chat history for session {session_id}: {e}")


@app.route('/api/v1/clear-session/<session_id>', methods=['DELETE'])
def clear_session_endpoint(session_id):
    """Endpoint to clear/delete a specific session"""
    try:
        file_path = get_chat_history_file_path(session_id)

        with file_lock:
            if os.path.exists(file_path):
                os.remove(file_path)
                return jsonify({"message": f"Session {session_id} cleared successfully"})
            else:
                return jsonify({"message": f"Session {session_id} not found"}), 404

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/v1/clean-history/<session_id>', methods=['POST'])
def clean_history_endpoint(session_id):
    """Endpoint to clean a specific session's history"""
    try:
        clean_existing_chat_history_file(session_id)
        return jsonify({"message": f"Chat history cleaned for session {session_id}"})
    except Exception as e:
        logging_error(f"Error cleaning chat history for session {session_id}: {e}")
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    print(f"Chat history directory: {os.path.abspath(CHAT_HISTORY_DIR)}")
    app.run(host="0.0.0.0", debug=True, port=100, threaded=True)