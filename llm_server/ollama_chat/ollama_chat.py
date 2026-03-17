from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.chat_history import InMemoryChatMessageHistory
from langchain_core.runnables.history import RunnableWithMessageHistory
from rag_utils import rag_retrieve, web_retrieve
import time

llm = ChatOllama(
    model = "qwen3:1.7b",
    temperature = 0.5,
    num_predict = 2048,
)

need_retrieve_prompt = ChatPromptTemplate.from_messages([
    ("system", """你是一个智能助手，负责判断用户的问题是否需要检索本地文档来回答。请只回答"是"或"否"，不需要解释。判断规则：
   - 本地文档：问题涉及到提供的文档内容（如Linux02：常用的基本命令）,则回答"是"；
   - 网页：问题涉及实时信息、公开网络数据、外部动态（如天气、新闻、实时事件、通用百科），则回答"否"；
示例1：
问题：Linux删除命令都是些什么？
答：是
示例2：
问题：今天的天气怎么样？
答：否"""),
    ("human", "{question}")
])

def need_retrieve(question):
    result = (need_retrieve_prompt | llm).invoke({"question": question})
    return "是" in result.content.strip()


def is_question_about_document(question, doc_names):
    """判断用户问题是否与上传的文档相关"""
    doc_check_prompt = ChatPromptTemplate.from_messages([
        ("system", f"""你是一个智能助手，负责判断用户的问题是否与上传的文档相关。请只回答"是"或"否"，不需要解释。
用户上传的文档名称：{', '.join(doc_names)}

判断规则：
- 如果问题明确提到文档、文件、上传的内容，或者问题内容与文档主题相关，回答"是"
- 如果问题是通用问题（如自我介绍、闲聊、与文档无关的技术问题），回答"否"

示例1：问题：文件里讲了什么？ 答：是
示例2：问题：你会什么？ 答：否
示例3：问题：帮我总结一下文档内容 答：是
示例4：问题：今天天气怎么样？ 答：否"""),
        ("human", "{question}")
    ])
    result = (doc_check_prompt | llm).invoke({"question": question})
    return "是" in result.content.strip()

prompt_template = ChatPromptTemplate.from_messages([
    ("system", "你是一个优秀的AI助手，可以根据用户问题进行回答。"),
    MessagesPlaceholder(variable_name='chat_history'),
    ("human", "用户问题：{question} \n 相关文档: {context}"),
])

chain = prompt_template | llm

# 会话存储（带过期清理机制）
store = {}
session_documents = {}
session_last_access = {}
SESSION_TIMEOUT = 3600  # 会话超时时间（秒）
MAX_SESSIONS = 100  # 最大会话数

def cleanup_expired_sessions():
    """清理过期的会话"""
    current_time = time.time()
    expired_sessions = [
        sid for sid, last_access in session_last_access.items()
        if current_time - last_access > SESSION_TIMEOUT
    ]
    for sid in expired_sessions:
        store.pop(sid, None)
        session_documents.pop(sid, None)
        session_last_access.pop(sid, None)
    
    if len(store) > MAX_SESSIONS:
        sorted_sessions = sorted(session_last_access.items(), key=lambda x: x[1])
        to_remove = len(store) - MAX_SESSIONS
        for sid, _ in sorted_sessions[:to_remove]:
            store.pop(sid, None)
            session_documents.pop(sid, None)
            session_last_access.pop(sid, None)

def get_session_history(session_id):
    cleanup_expired_sessions()
    session_last_access[session_id] = time.time()
    if session_id not in store:
        store[session_id] = InMemoryChatMessageHistory()
    return store[session_id]

def clear_session(session_id):
    """清理指定会话的所有数据"""
    store.pop(session_id, None)
    session_documents.pop(session_id, None)
    session_last_access.pop(session_id, None)

def store_session_documents(session_id, contents, file_names):
    """将上传的文档内容存储到会话中"""
    session_last_access[session_id] = time.time()
    if session_id not in session_documents:
        session_documents[session_id] = []
    for content, name in zip(contents, file_names):
        session_documents[session_id].append({"name": name, "content": content})

def get_session_documents(session_id):
    """获取当前会话的所有文档内容"""
    if session_id not in session_documents:
        return ""
    docs = session_documents[session_id]
    if not docs:
        return ""
    return "\n\n".join([f"【文档: {doc['name']}】\n{doc['content']}" for doc in docs])

def get_session_document_names(session_id):
    """获取当前会话的所有文档名称"""
    if session_id not in session_documents:
        return []
    return [doc['name'] for doc in session_documents[session_id]]

chatbot = RunnableWithMessageHistory(
    runnable=chain,
    get_session_history=get_session_history,
    input_messages_key='question',
    history_messages_key='chat_history'
)


def chat_stream(question, session_id):
    try:
        session_doc_content = get_session_documents(session_id)
        doc_names = get_session_document_names(session_id)
        
        use_uploaded_doc = False
        if session_doc_content and doc_names:
            use_uploaded_doc = is_question_about_document(question, doc_names)
        
        if use_uploaded_doc:
            print("使用会话文档 + 大模型知识")
            context = f"以下是用户上传的参考文档，请结合你自身的知识来回答用户关于这些文档的问题：\n\n{session_doc_content}"
        else:
            is_need_local_retrieve = need_retrieve(question)
            if is_need_local_retrieve:
                print("使用本地知识库检索")
                context = rag_retrieve.search(question)
            else:
                print("通过网络检索")
                context = web_retrieve.web_search(question)
        
        # 确保 context 是字符串
        if not context:
            context = "无相关文档"

        result = chatbot.stream(
            {'question': question, 'context': context},
            config={"configurable": {"session_id": session_id}}
        )

        for chunk in result:
            content = chunk.content
            print(content, end='', flush=True)
            yield content
    except Exception as e:
        print(f"对话生成失败: {e}")
        yield f"抱歉，处理您的问题时出现错误：{str(e)}"


if __name__ == '__main__':
    for chunk in chat_stream("我叫粽子，你叫什么名字？", "test"):
        pass
