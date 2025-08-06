'''
Flask : Web API Entrypoint
'''
import sys
sys.path.append('/mnt/Vectorization')

import urllib3
import os
import json
import signal
from utils import logging_info, logging_error
import traceback
from main import vectorize_text

from flask import Flask, request, Response
from flask import json, jsonify

# Create Flask APP
app = Flask(__name__)

# V1 API sRoutes
# -----------------------------------------------------------------------------

@app.route('/api/v1/health', methods=['GET'])
def health_check():
    '''
    Health check API
    '''
    return "I'm Healthy"

@app.route('/api/v1/vectorization', methods=['POST'])
def generate_vector_embeddings():
    try:
        doc_id = request.form.get('docId')
        input_json_str = request.form.get('list_of_texts')
        option = request.form.get('remove_stop_words')

        missing_params = []
        if not doc_id:
            missing_params.append('docId')
        if not input_json_str:
            missing_params.append('list_of_texts')
        if not option:
            missing_params.append('remove_stop_words')

        # Return error if required parameters are missing
        if missing_params:
            return jsonify({'Error': 'Missing required parameters: ' + ', '.join(missing_params)})

        try:
            input_json = json.loads(input_json_str)
        except json.JSONDecodeError:
            return jsonify({'Error': 'Invalid JSON format'})

        if not isinstance(input_json, dict) or not input_json:
            return jsonify({'Error': 'Input JSON is either not a dictionary or is empty'})

        if isinstance(option, bool):
            remove_stopwords_option = option
        elif isinstance(option, str):
            remove_stopwords_option = option.lower() == 'true'
        else:
            raise ValueError("Invalid type for 'option'. Expected bool or string.")

        logging_info("Vectorization has started for docId {}".format(doc_id))
        logging_info("docId " + str(doc_id) + " InputJson " + str(input_json))
        logging_info("docId " + str(doc_id) + " Option " + str(option))

        result=vectorize_text(input_json,remove_stopwords_option)
        # logging_info("docId" + str(doc_id)  + " Result " + json.dumps(result))
        logging_info("Vectorization has been completed for docId {}".format(doc_id))
        return jsonify(result)

    except Exception as e:
        logging_error(f"Exception Error: {str(traceback.format_exc())}")
        return jsonify({'Exception Error': '{}'.format(e)})

if __name__ == '__main__':
    app.run(host="0.0.0.0", debug=True, port=80, threaded=True)

