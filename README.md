# Data Cleanup Chatbot

This project is a simple tool for cleaning messy CSV data using plain English. Instead of writing Pandas code manually, you can just describe what’s wrong with your data and the app will try to fix it for you.

The idea comes from the ChatPipe paper, but this version is more focused on being easy to use and easy to understand.

## Setup

### 1. Install dependencies
```
pip install -r requirements.txt
```

### 2. Make sure Ollama is running
Open a terminal and run:
```
ollama serve
```
Leave that terminal open.

### 3. Run the app
In a separate terminal:
```
streamlit run app.py
```

The app will open in your browser at http://localhost:8501

## What it does
- Upload a CSV file
- Type a cleaning request (like “remove the LANE_CNT column” or “fill missing values with N”)
- The app sends your request to a local LLM (Ollama)
- The model generates Pandas code
- The code is run on your dataset
- You can see the updated data and download it

There’s also a cleaning report that logs what actions were applied.

## Limitations
- The LLM doesn’t always return perfect code
- Sometimes the generated code needs to be cleaned before running
- More complex transformations (like merging multiple columns) can be unreliable

So this works best for simple cleaning tasks.
