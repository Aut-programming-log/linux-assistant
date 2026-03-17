import re
from langchain_community.tools import DuckDuckGoSearchResults
from langchain_community.document_loaders import WebBaseLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

from rag_utils.translator import translate

# 初始化搜索引擎，使用 DuckDuckGoSearchResults 获取带 URL 的结构化结果
search = DuckDuckGoSearchResults(num_results=3)

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=512,
    chunk_overlap=50,
    separators=["\n\n", "\n", " "]
)

def web_search(question):
    """
    构建网页搜索函数，返回纯文本内容（而非 Document 对象）
    """
    try:
        # 先将中文问题翻译成英文，提高搜索效果
        translated_question = translate(question)
        print(f"翻译后的搜索词: {translated_question}")
        
        search_result = search.run(translated_question)
        
        # DuckDuckGoSearchResults 返回格式: [snippet: xxx, title: xxx, link: https://...]
        urls = re.findall(r'link:\s*(https?://[^\s,\]]+)', search_result)
        urls = urls[:2]  # 取前2个URL
        
        if not urls:
            # 没有提取到 URL 时，直接返回搜索摘要作为上下文
            if search_result.strip():
                return search_result
            return ""
    except Exception as e:
        print(f"网页搜索失败：{e}")
        return ""

    # 加载URL并分割文档
    text_contents = []
    for url in urls:
        try:
            loader = WebBaseLoader(web_path=url)
            raw_docs = loader.load()
            if not raw_docs:
                continue
            # 分割文档
            splits = text_splitter.split_documents(raw_docs)
            for split in splits:
                text_contents.append(f"[来源: {url}]\n{split.page_content}")
        except Exception as e:
            print(f"加载网页 {url} 失败：{e}")
            continue

    # 如果网页加载全部失败，返回搜索摘要作为兜底
    if not text_contents:
        return search_result

    return "\n\n---\n\n".join(text_contents)
