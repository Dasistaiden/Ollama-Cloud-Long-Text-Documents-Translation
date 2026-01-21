# ollama_longdoc_trans/translate.py
import os
from ollama import Client
from dotenv import load_dotenv
from .glossary_utils import load_glossary, build_glossary_block  # 新增

load_dotenv()

MODEL = 'gpt-oss:120b'

# 啟動時載入 glossary（找不到就給空 list）
try:
    GLOSSARY_ROWS = load_glossary("data/glossary.csv")
except FileNotFoundError:
    GLOSSARY_ROWS = []


def get_client() -> Client:
    api_key = os.environ.get("OLLAMA_API_KEY")
    if not api_key:
        raise RuntimeError("OLLAMA_API_KEY is not set in environment variables")

    client = Client(
        host="https://ollama.com",
        headers={"Authorization": "Bearer " + api_key},
    )
    return client


def translate_chunk(chunk: str, src_lang: str = "en", tgt_lang: str = "zh-Hant") -> str:
    client = get_client()

    # 依 target 語言決定自然語言描述
    if tgt_lang in ["zh-Hant", "zh_TW", "zh-HK"]:
        tgt_desc = "Traditional Chinese (Taiwan-style)"
    elif tgt_lang in ["zh-Hans", "zh_CN", "zh-SG"]:
        tgt_desc = "Simplified Chinese"
    else:
        tgt_desc = tgt_lang

    system_prompt = (
    "You are a professional literary translator. "
    "Your task is to translate the user's message from {src} into {tgt_desc}.\n\n"
    "Translation requirements:\n"
    "1. Always write in {tgt_desc}, and never use Simplified Chinese.\n"
    "2. Translate ALL English words and sentences into {tgt_desc}; "
    "   do not leave any English in the output except for proper names "
    "   (person names, place names, brand names) when necessary.\n"
    "3. Preserve the original meaning and tone as accurately as possible, "
    "   and keep the paragraph and line breaks aligned with the source.\n"
    "4. Do NOT add explanations, comments, or notes; output only the translated text.\n\n"
    "Glossary:\n"
    "{glossary}\n\n"
    "When a word or phrase in the source text appears in the glossary above, "
    "you MUST use the glossary's {tgt_desc} translation consistently.\n"
        ).format(src=src_lang, tgt_desc=tgt_desc, glossary="data/glossary.csv")

    # 只挑這個 chunk 會用到的 glossary
    glossary_block = build_glossary_block(GLOSSARY_ROWS, chunk)

    user_content = ""
    if glossary_block:
        user_content += glossary_block + "\n\n"
    user_content += chunk

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_content},
    ]

    resp = client.chat(
        model=MODEL,
        messages=messages,
        stream=False,
    )

    if isinstance(resp, dict):
        return resp["message"]["content"]
    return resp.message.content
