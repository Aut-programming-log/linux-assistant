import os
import sys

from langchain_community.document_loaders import UnstructuredMarkdownLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_ollama import OllamaEmbeddings
from langchain_community.vectorstores import FAISS

# 文档读取
def load_document(file_path):
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"文件不存在: {file_path}")
    loader = UnstructuredMarkdownLoader(file_path)
    docs = loader.load()
    print(f"已加载文档，共 {len(docs)} 个片段")
    return docs


# 文档分割
# chunk_size: 每个段落的字符数。
# chunk_overlap：段落的滑动窗口。
# separators：切割时按照哪种分隔符进行切割，是一个数组，切割时按照数组的下标顺序作为优先级进行分割。
def split_document(docs):
    spliter = RecursiveCharacterTextSplitter(
        chunk_size=512,
        chunk_overlap=50,
        separators=["\n\n", "\n", " "]
    )
    chunks = spliter.split_documents(docs)
    print(f"文档分割完成，共 {len(chunks)} 个块")
    return chunks

# 向量化和存储
def save_document(chunks, index_name="default"):
    # 初始化词嵌入模型
    embeddings = OllamaEmbeddings(
        model="nomic-embed-text:latest"
    )

    # 初始化向量数据库
    vectorstore = FAISS.from_documents(chunks, embeddings)
    # 保存向量数据
    path = os.path.join(os.path.dirname(__file__), '..', 'faiss_index', index_name)
    os.makedirs(path, exist_ok=True)
    vectorstore.save_local(path)
    print(f"向量索引已保存到: {path}")

# 索引阶段的程序是可以独立于django框架运行的，即不在django框架中的程序。
# 主要任务是生成向量数据库
if __name__ == '__main__':
    # 支持命令行传入文件路径，或使用默认路径
    if len(sys.argv) > 1:
        file_path = sys.argv[1]
    else:
        # 默认使用相对路径
        file_path = os.path.join(os.path.dirname(__file__), '..', 'Linux02：常用的基本命令.md')
    
    print(f"正在处理文件: {file_path}")
    docs = load_document(file_path)
    chunks = split_document(docs)
    save_document(chunks)

