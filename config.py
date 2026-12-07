import os
RIVER_MODEL = os.getenv("RIVER_MODEL", "deepseek-ai/DeepSeek-V4.1-Flash")
MAX_UPLOAD_SIZE_MB = 20
MAX_DOCUMENT_CHARS = 50_000

def get_river_api_key() -> str | None:
    env_key = os.getenv("RIVER_API_KEY")
    if env_key:
        return env_key.strip()
    try:
        import streamlit as st
        secret_key = st.secrets.get("RIVER_API_KEY")
        if secret_key:
            return str(secret_key).strip()
    except Exception:
        pass
    return None
