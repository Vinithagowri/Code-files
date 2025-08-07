import pandas as pd
import uuid
import requests
import time
import json
from datetime import datetime

# Generate dynamic OUTPUT_PATH with timestamp
timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

# File paths
EXCEL_PATH = r"C:\Users\VINITHA\Downloads\template\GenAI pipeline_ SearchChat Test template 1.xlsx"
OUTPUT_PATH = fr"C:\Users\VINITHA\Downloads\template\GenAI pipeline_ SearchChat Test report_{timestamp}.xlsx"

API_URL = "http://ga-dev-vespa.ecarevantage.com:302/api/v1/summarize"
API_URL2 = "http://ga-dev-vespa.ecarevantage.com:202/api/v1/userChat"

# Batch range (1-based index like Excel)
start_row = 1  # inclusive
end_row = 14    # inclusive
# end_row = 34    # inclusive

# Read Excel file
df = pd.read_excel(EXCEL_PATH)

# Ensure "Summary", "Duration", "Steps", "GA Summary", and "GA Rephrased Question" columns exist
if "Summary" not in df.columns:
    df["Summary"] = ""  # Default to empty string
else:
    df["Summary"] = df["Summary"].astype("object")  # Ensure it's an object type

if "Duration" not in df.columns:
    df["Duration"] = 0.0
if "Plan" not in df.columns:
    df["Plan"] = ""
if "Results" not in df.columns:
    df["Results"] = ""
if "Prompt" not in df.columns:
    df["Prompt"] = ""
if "GA Summary" not in df.columns:
    df["GA Summary"] = ""
if "GA Rephrased Question" not in df.columns:
    df["GA Rephrased Question"] = ""
if "GA Duration" not in df.columns:
    df["GA Duration"] = 0.0

# Convert to zero-based index
start_idx = start_row - 1
end_idx = end_row

# Initialize session_id
session_id = None

# Process batch range only
for index in range(start_idx, end_idx):
    row = df.iloc[index]
    question = row.get("Question")
    q_type = str(row.get("Q Type")).strip().lower()

    # Determine session_id
    if q_type == "main":
        session_id = str(uuid.uuid4())  # Generate new session_id

    if not question or not session_id:
        print(f"[SKIPPED] Row {index+1}: Missing question or session_id")
        continue

    payload = {
        "question": question,
        "session_id": session_id
    }

    try:
        start_time = time.time()

        # First API call to summarize
        response = requests.post(API_URL, json=payload)
        response.raise_for_status()
        result = response.json()

        elapsed_time = round(time.time() - start_time, 2)

        # Extract Summary, Plan, Results, Prompt
        summary = result.get("summary", {}).get("summary", "")
        if summary:
            df.at[index, "Summary"] = summary
        else:
            df.at[index, "Summary"] = json.dumps(result)

        plan = result.get("summary", {}).get("plan", {})
        df.at[index, "Plan"] = json.dumps(plan)

        results = result.get("summary", {}).get("results", [])
        df.at[index, "Results"] = json.dumps(results)

        final_prompt = result.get("summary", {}).get("final_prompt", "")
        df.at[index, "Prompt"] = final_prompt

        df.at[index, "Duration"] = elapsed_time
        print(f"[SUCCESS] Row {index+1}: Summary and Steps added in {elapsed_time}s.")

        # Second API call to get rephrased question and GA summary
        payload2 = {
            "question": question,
            "session_id": session_id
        }

        start_time2 = time.time()  # Start timer for API_URL2

        response2 = requests.post(API_URL2, json=payload2)
        response2.raise_for_status()
        result2 = response2.json()

        # Extract GA Summary and Rephrased Question
        ga_summary = result2.get("summary", "")
        ga_rephrased_question = result2.get("rephrased_question", "")

        df.at[index, "GA Summary"] = ga_summary
        df.at[index, "GA Rephrased Question"] = ga_rephrased_question

        # Extract GA Duration
        elapsed_time2 = round(time.time() - start_time2, 2)
        df.at[index, "GA Duration"] = elapsed_time2  # Add it to the dataframe

        print(f"[SUCCESS] Row {index + 1}: GA Summary, Rephrased Question, and GA Duration added in {elapsed_time2}s.")

    except Exception as e:
        elapsed_time = round(time.time() - start_time, 2)
        print(f"[ERROR] Row {index+1}: {e}")
        df.at[index, "Summary"] = f"Error: {e}"
        df.at[index, "Duration"] = elapsed_time

    time.sleep(1)

# Save updated file
df.to_excel(OUTPUT_PATH, index=False)
print(f"\nBatch {start_row} to {end_row} processed. File saved to: {OUTPUT_PATH}")