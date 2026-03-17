"""
URL configuration for llm_server project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from chat import chat

# 该文件主要是做url地址和API接口方法映射
# path: 参数1：自定义url地址；参数2：url地址需要映射的API接口。
# 注意：参数2中API接口方法后边不能带小括号。

urlpatterns = [
    path('admin/', admin.site.urls),
    path('chat/chat', chat.chat),
    path('chat/session', chat.generate_session_id),
    path('chat/upload', chat.upload_files),
]
