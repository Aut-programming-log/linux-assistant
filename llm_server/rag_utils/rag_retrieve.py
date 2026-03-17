"""
1.加载向量数据库
1.1 注意：检索时词嵌入模型要和索引阶段使用的词嵌入模型一致
2.对用户问题向量化，然后到向量数据库中进行相似度检索（默认使用余弦相似度）
"""
import os

from langchain_community.vectorstores import FAISS
from langchain_ollama import OllamaEmbeddings

# 初始化词嵌入模型
embeddings = OllamaEmbeddings(
    model="nomic-embed-text:latest"
)

# 延迟加载向量数据库，避免启动时报错
_vectorstore = None

def get_vectorstore():
    """延迟加载向量数据库，使用模块相对路径确保一致性"""
    global _vectorstore
    if _vectorstore is None:
        # 使用模块所在目录的相对路径，与 rag_indexing.py 保持一致
        index_path = os.path.join(os.path.dirname(__file__), '..', 'faiss_index', 'default')
        index_path = os.path.abspath(index_path)  # 转为绝对路径
        if not os.path.exists(index_path):
            raise FileNotFoundError(f"向量索引不存在，请先运行 rag_indexing.py 构建索引: {index_path}")
        _vectorstore = FAISS.load_local(
            index_path,
            embeddings=embeddings,
            allow_dangerous_deserialization=True
        )
    return _vectorstore

def search(question):
    """
    对用户问题进行检索，返回相关文档的纯文本内容（而非 Document 对象）
    """
    try:
        vectorstore = get_vectorstore()
        results = vectorstore.similarity_search(question, k=5)
        # 将 Document 列表转换为纯文本
        if not results:
            return ""
        text_contents = [doc.page_content for doc in results]
        return "\n\n---\n\n".join(text_contents)
    except FileNotFoundError as e:
        print(f"检索失败: {e}")
        return ""
    except Exception as e:
        print(f"检索出错: {e}")
        return ""