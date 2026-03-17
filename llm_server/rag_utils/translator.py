from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from langdetect import detect, LangDetectException

# 初始化翻译模型，用于翻译功能
translator_llm = ChatOllama(
    model = "lauchacarro/qwen2.5-translator:latest",
    temperature=0.1,
    num_predict=1024,
)

# 判断是否包含中文字符
def _has_chinese(text):
    return any('\u4e00' <= ch <= '\u9fff' for ch in text)

# 初始化翻译提示词的模板，中文->英文
prompt_translate_to_en = ChatPromptTemplate.from_messages([
    ("system", "你是专业的中文翻译助手，仅将输入的中文内容翻译成英文，只返回翻译结果，不要添加任何额外解释、问候语或备注。"),
    ("human", "{text}")
])

# 初始化翻译提示词的模板，英文->中文
prompt_translate_to_zh = ChatPromptTemplate.from_messages([
    ("system", "你是专业的翻译助手，仅将输入的内容翻译成中文，只返回翻译结果，不要添加任何额外解释、问候语或备注。"),
    ("human", "{text}")
])

# 翻译链
translate_to_en_chain = prompt_translate_to_en | translator_llm
translate_to_zh_chain = prompt_translate_to_zh | translator_llm

def translate_to_english(text):
    """
    将中文文本翻译成英文，用于提高网络搜索效果。
    如果输入是英文或其他语言，直接返回原文。
    """
    if not text or not text.strip():
        return text
    
    try:
        lang = detect(text)
        # 检测为中文则翻译，否则返回原文
        if lang in ['zh-cn', 'zh', 'zh-tw']:
            translate_result = translate_to_en_chain.invoke({"text": text})
            translated = translate_result.content.strip()
            # 确保翻译结果有效
            if translated:
                return translated
            return text
        else:
            return text
    except LangDetectException:
        # 语言检测失败时返回原文
        return text
    except Exception as e:
        # 翻译失败时返回原文，不影响主流程
        print(f"翻译失败: {e}")
        return text

def translate_to_chinese(text):
    """
    将英文或其他语言翻译成中文。
    如果输入已包含中文，直接返回原文。
    """
    if not text or not text.strip():
        return text

    if _has_chinese(text):
        return text

    try:
        translate_result = translate_to_zh_chain.invoke({"text": text})
        translated = translate_result.content.strip()
        if translated:
            return translated
        return text
    except Exception as e:
        print(f"翻译失败: {e}")
        return text

# 兼容旧接口
translate = translate_to_english
