# AI Document Intelligence

Streamlit application for extracting and analyzing PDF text using River Inference and DeepSeek V4.1 Flash.

## Setup

```bash
python -m venv .venv
pip install -r requirements.txt
```

Create `.streamlit/secrets.toml`:

```toml
RIVER_API_KEY = "rv-your-key"
```

The app calls `https://api.river.ai/v1/chat/completions` with Python's standard-library HTTP client; it does not require the OpenAI SDK. Set `RIVER_MODEL` to override the default `deepseek-ai/DeepSeek-V4.1-Flash` model.

Run with `streamlit run app.py`.

## Features

- Czech, English, and Russian interface; Czech is the default.
- System, light, and dark appearance; system preference is the default.
- Per-analysis answer-detail sliders that also cap output tokens.
- PDF validation, page-aware extraction, recent files, and TXT download.
- Summary, document questions, facts, risks, and contradiction review.
- Local page selection and per-session result cache to reduce token usage.

Analysis uses the full extracted text of each document. Scanned pages are not OCR-processed. Documents over the configured size or text limit are rejected without truncation. Recent files and results are held in session memory only. Risk review is informational, not legal advice.
