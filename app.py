import streamlit as st
import pandas as pd
import requests
import traceback

# keeps the app looking right
st.set_page_config(page_title="Data Cleanup Chatbot", layout="wide")

# session state
if "df" not in st.session_state:
    st.session_state.df = None

if "original_df" not in st.session_state:
    st.session_state.original_df = None

if "cleaning_log" not in st.session_state:
    st.session_state.cleaning_log = []

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "llama3.2:latest"

# preps the llm for how to respond and then send in the users request
def ask_llm(user_message, df):
    sample = df.head(3).to_string()

    prompt = f"""
    You are helping clean a dataset using pandas.

    Here is a sample of the data:
    {sample}

    Task: {user_message}

    The dataframe is named df.

    Return ONLY pandas code that modifies df.
    Do NOT include imports.
    Do NOT include explanations.
    Do NOT include markdown fences.
    """

    try:
        response = requests.post(
            OLLAMA_URL,
            json={"model": MODEL, "prompt": prompt, "stream": False, "options": {"num_predict": 300}},
            timeout=120,
        )
        response.raise_for_status()
        raw = response.json().get("response", "").strip()

        code = raw.replace("```python", "").replace("```", "").strip()

        lines = []
        for line in code.splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith("import "):
                continue
            lines.append(line)

        code = "\n".join(lines).strip()

        return {"code": code, "explanation": "Applied the cleaning transformation."}
    except requests.exceptions.ConnectionError:
        return {"code": "", "explanation": "Could not connect to Ollama. Make sure it is running."}
    except requests.exceptions.Timeout:
        return {"code": "", "explanation": "Ollama timed out. Try a simpler request."}
    except Exception as e:
        return {"code": "", "explanation": f"Something went wrong: {e}"}

# runs the code the llm returned
def run_code(code, df):
    try:
        local_vars = {"df": df.copy(), "pd": pd}
        exec(code, {}, local_vars)
        return local_vars["df"], None
    except Exception as e:
        return df, str(e)

# displays the code that has been run so far for user validation
def generate_report(log):
    if not log:
        return "No cleaning steps applied yet."

    lines = ["DATA CLEANING REPORT", "=" * 40, ""]

    for i, entry in enumerate(log, 1):
        lines.append(f"Step {i}:")
        lines.append(f"User request: {entry['request']}")
        lines.append("Code:")
        lines.append(entry["code"])
        lines.append("")
        lines.append("-" * 40)

    lines.append(f"Total steps applied: {len(log)}")
    return "\n".join(lines)


# sidebar for uploading the csv
# upload
with st.sidebar:
    uploaded = st.file_uploader("Upload CSV", type="csv")

    if uploaded is not None:
        file_id = uploaded.name + str(uploaded.size)

        if st.session_state.get("file_id") != file_id:
            df = pd.read_csv(uploaded)
            st.session_state.df = df.copy()
            st.session_state.original_df = df.copy()
            st.session_state.cleaning_log = []
            st.session_state.file_id = file_id

    if st.session_state.df is not None:
        if st.button("Reset"):
            st.session_state.df = st.session_state.original_df.copy()
            st.rerun()

        st.download_button(
            "Download cleaned CSV",
            data=st.session_state.df.to_csv(index=False).encode(),
            file_name="cleaned_data.csv",
            mime="text/csv",
        )

# main
st.title("Data Cleanup Chatbot")
st.caption("Clean CSV data with plain-English prompts using Ollama.")

if st.session_state.df is None:
    st.info("Upload a CSV file in the sidebar to get started.")
    st.stop()

# chat
st.subheader("Chat with your data")

with st.form("clean_form", clear_on_submit=True):
    user_input = st.text_input("Describe a cleaning task")
    submitted = st.form_submit_button("Run")

if submitted and user_input:
    result = ask_llm(user_input, st.session_state.df)
    code = result["code"]

    new_df, error = run_code(code, st.session_state.df)

    if error:
        st.error(error)
    else: 
        st.session_state.df = new_df
        st.session_state.cleaning_log.append({
            "request": user_input,
            "code": code,
        })
        st.success("Cleaning applied!")

# data
st.subheader("Data Preview")

col1, col2, col3 = st.columns(3)
col1.metric("Rows", f"{len(st.session_state.df):,}")
col2.metric("Columns", len(st.session_state.df.columns))
col3.metric("Missing Values", f"{st.session_state.df.isnull().sum().sum():,}")

st.dataframe(st.session_state.df.head(50), use_container_width=True)

# report

st.subheader("Cleaning Report")

if not st.session_state.cleaning_log:
    st.info("No cleaning steps applied yet.")
else:
    st.text(generate_report(st.session_state.cleaning_log))