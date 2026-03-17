# django框架中的API接口
import json
import uuid

from django.http import StreamingHttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from ollama_chat import ollama_chat


@csrf_exempt
def chat(request):
    if request.method != 'POST':
        return JsonResponse({"code": 400, "msg": "请求方法错误"})
    
    try:
        messages = request.POST.get('messages')
        if not messages:
            return JsonResponse({"code": 400, "msg": "缺少 messages 参数"})

        messages = json.loads(messages)
        question = messages.get("question")
        if not question:
            return JsonResponse({"code": 400, "msg": "缺少 question 参数"})

        session_id = request.headers.get("X-Chat-Session-ID")
        if not session_id:
            return JsonResponse({"code": 400, "msg": "缺少会话ID"})

        res = ollama_chat.chat_stream(question, session_id)
        return StreamingHttpResponse(res, content_type='text/plain')
    except json.JSONDecodeError:
        return JsonResponse({"code": 400, "msg": "messages 格式错误"})
    except Exception as e:
        return JsonResponse({"code": 500, "msg": f"服务器错误: {str(e)}"})

# 获取或创建session_id
# 新创建的session_id会返回给前端，前端获取到session_id后，会保存在前端缓存中。以后每次发送用户问题请求时，都要携带session_id。
def generate_session_id(request):
    # 创建一个uuid作为session_id。
    session_id = str(uuid.uuid4())

    data = {"code": 200, "data": session_id}
    return JsonResponse(data)

# 上传文件接口
@csrf_exempt
def upload_files(request):
    if request.method != 'POST':
        return JsonResponse({"code": 400, "msg": "请求方法错误"})
    
    session_id = request.headers.get("X-Chat-Session-ID")
    if not session_id:
        return JsonResponse({"code": 400, "msg": "缺少会话ID"})
    
    files = request.FILES.getlist('files')
    if not files:
        return JsonResponse({"code": 400, "msg": "未选择文件"})
    
    try:
        file_contents = []
        file_names = []
        for f in files:
            # 尝试多种编码解码文件内容
            raw_content = f.read()
            content = None
            for encoding in ['utf-8', 'gbk', 'gb2312', 'utf-16', 'latin-1']:
                try:
                    content = raw_content.decode(encoding)
                    break
                except (UnicodeDecodeError, LookupError):
                    continue
            if content is None:
                # 最后使用 errors='replace' 强制解码
                content = raw_content.decode('utf-8', errors='replace')
            file_contents.append(content)
            file_names.append(f.name)
        
        # 将文件内容存储到会话上下文中
        ollama_chat.store_session_documents(session_id, file_contents, file_names)
        
        return JsonResponse({
            "code": 200, 
            "msg": f"已成功上传 {len(files)} 个文档"
        })
    except Exception as e:
        return JsonResponse({"code": 500, "msg": f"文件处理失败: {str(e)}"})