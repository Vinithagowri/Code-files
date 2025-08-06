from sentence_transformers import SentenceTransformer
from nltk.corpus import stopwords
from settings import *
from utils import logging_info, logging_error
import traceback
import nltk
nltk.download('stopwords')

stop_words = set(stopwords.words('english'))

model = SentenceTransformer('BAAI/bge-base-en-v1.5')

def remove_stopwords_from_words(words):
    return [word for word in words if word.lower() not in stop_words]
def vectorize_text(input_json,remove_stopwords):
    try:

        input_json_normalized = {k.lower(): v for k, v in input_json.items()}

        texts = input_json_normalized.get('texts')


        if texts is None:
            raise KeyError("'texts' key is missing or incorrect in the input JSON")

        # result = []
        # current_id = 1
        original_texts=[]

        if remove_stopwords:
            original_texts = texts
            texts = remove_stopwords_from_words(texts)
        result = []
        original_idx = 0

        # Loop through texts in batches
        for i in range(0, len(texts), batch_size):
            batch_texts = texts[i:i + batch_size]
            try:

                embeddings = model.encode(batch_texts, batch_size=batch_size)


                for emb in embeddings:

                    while original_idx < len(original_texts) and original_texts[original_idx] not in batch_texts:
                        original_idx += 1
                    result.append(
                        {
                            "id": original_idx + 1,
                            "vector_embeddings": emb.tolist(),
                        }
                    )
                    original_idx += 1
            except Exception as e:
                logging_error(f"Error encoding batch starting at index {i}: {str(traceback.format_exc())}")
                continue

        return {"message":"Success","embeddings": result}

    except KeyError as e:
        error_message = f"Key error: {str(traceback.format_exc())}. Please provide the correct 'texts' key in the input JSON."
        logging_error(error_message)
        return {"error": error_message}

    except Exception as e:
        error_message = f"An unexpected error occurred: {str(traceback.format_exc())}"
        logging_error(error_message)
        return {"error": error_message}
