from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
import os

load_dotenv()

dashscope_api_key = os.getenv("DASHSCOPE_API_KEY")
dashscope_base_url = os.getenv(
    "DASHSCOPE_BASE_URL",
    "https://dashscope.aliyuncs.com/compatible-mode/v1"
)
dashscope_model = os.getenv("DASHSCOPE_MODEL", "qwen-plus")

def get_llm():
    return ChatOpenAI(
        api_key=dashscope_api_key,
        base_url=dashscope_base_url,
        model=dashscope_model,
        temperature=0.2,
    )