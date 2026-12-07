from config import RIVER_MODEL, MAX_DOCUMENT_CHARS, MAX_UPLOAD_SIZE_MB

def test_model_is_configured():
    assert RIVER_MODEL == "deepseek-ai/DeepSeek-V4.1-Flash"

def test_mvp_limits_are_positive():
    assert MAX_DOCUMENT_CHARS > 0
    assert MAX_UPLOAD_SIZE_MB > 0
