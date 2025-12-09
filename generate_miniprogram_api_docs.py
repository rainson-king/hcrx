#!/usr/bin/env python3
"""
小程序API文档生成脚本
基于项目配置生成完整的小程序API文档，不依赖数据库等复杂组件
"""

import json
import os
from pathlib import Path

def create_miniprogram_api_documentation():
    """创建完整的小程序API文档"""
    
    # 基于项目的实际配置创建小程序API文档
    api_docs = {
        "openapi": "3.0.2",
        "info": {
            "title": "小程序API接口文档",
            "description": """
# 小程序API接口文档

## 系统概述
这是基于FastAPI框架开发的小程序后端API系统，提供完整的用户管理、聊天功能、企业查询、订单管理、法律咨询等功能。

## 主要功能模块
- **用户管理**: 微信登录、手机号绑定、用户信息管理等
- **聊天功能**: 会话管理、消息收发、语音转文字、TTS等
- **企业查询**: 企业信息查询、报告生成、授权管理等
- **订单管理**: 订单创建、支付、商品管理等
- **法律咨询**: 文档管理、合同审核、风险分析等
- **AI代理**: Agent管理、RAG文档阅读等

## 技术特性
- 基于FastAPI框架，支持异步处理
- JWT身份认证和权限控制
- Redis缓存和会话管理
- 微信支付集成
- 语音识别和合成
- AI智能问答
            """,
            "version": "1.0.0",
            "contact": {
                "name": "华城瑞讯",
                "email": "support@example.com"
            },
            "license": {
                "name": "MIT",
                "url": "https://opensource.org/licenses/MIT"
            }
        },
        "servers": [
            {
                "url": "http://localhost:9099/dev-api",
                "description": "开发环境"
            }
        ],
        "tags": [
            {"name": "用户认证", "description": "微信登录、手机号绑定、用户信息管理等"},
            {"name": "聊天功能", "description": "会话管理、消息收发、语音处理等"},
            {"name": "企业查询", "description": "企业信息查询、报告生成、授权管理等"},
            {"name": "订单管理", "description": "订单创建、支付、商品管理等"},
            {"name": "法律咨询", "description": "文档管理、合同审核、风险分析等"},
            {"name": "AI代理", "description": "Agent管理、RAG文档阅读等"},
            {"name": "文件管理", "description": "文件上传、下载、管理等"},
            {"name": "数据工具", "description": "数据解析、报表生成等"}
        ],
        "paths": {
            # 用户认证相关接口
            "/app/user/loginByWechat": {
                "get": {
                    "tags": ["用户认证"],
                    "summary": "微信登录",
                    "description": "根据wx.login获取的code来登录,无需携带token",
                    "parameters": [
                        {
                            "name": "code",
                            "in": "query",
                            "description": "微信登录code",
                            "required": True,
                            "schema": {"type": "string"}
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "登录成功",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "code": {"type": "integer"},
                                            "msg": {"type": "string"},
                                            "data": {
                                                "type": "object",
                                                "properties": {
                                                    "token": {"type": "string", "description": "访问令牌"},
                                                    "user": {"type": "object", "description": "用户信息"}
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/app/user/loginBySmsCode": {
                "post": {
                    "tags": ["用户认证"],
                    "summary": "手机验证码登录",
                    "description": "手机验证码登录,没注册过的会直接注册",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "phone": {"type": "string", "description": "手机号"},
                                        "code": {"type": "string", "description": "验证码"}
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "登录成功",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "code": {"type": "integer"},
                                            "msg": {"type": "string"},
                                            "data": {"type": "object"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/app/user/getUserInfo": {
                "get": {
                    "tags": ["用户认证"],
                    "summary": "获取用户信息",
                    "description": "根据token获取用户信息,需携带token",
                    "security": [{"bearerAuth": []}],
                    "responses": {
                        "200": {
                            "description": "成功",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "code": {"type": "integer"},
                                            "msg": {"type": "string"},
                                            "data": {"type": "object"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/app/user/update": {
                "post": {
                    "tags": ["用户认证"],
                    "summary": "更新用户信息",
                    "description": "更新用户头像和user_name,需携带token",
                    "security": [{"bearerAuth": []}],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "avatar": {"type": "string", "description": "头像URL"},
                                        "user_name": {"type": "string", "description": "用户名"}
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "更新成功",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "code": {"type": "integer"},
                                            "msg": {"type": "string"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            
            # 聊天功能相关接口
            "/app/chat/query": {
                "get": {
                    "tags": ["聊天功能"],
                    "summary": "查询用户会话",
                    "description": "搜索当前用户的会话,rows中的模型是AppSessionModel",
                    "security": [{"bearerAuth": []}],
                    "parameters": [
                        {
                            "name": "pageNum",
                            "in": "query",
                            "description": "页码",
                            "required": False,
                            "schema": {"type": "integer", "default": 1}
                        },
                        {
                            "name": "pageSize",
                            "in": "query",
                            "description": "每页数量",
                            "required": False,
                            "schema": {"type": "integer", "default": 10}
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "成功",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "code": {"type": "integer"},
                                            "msg": {"type": "string"},
                                            "data": {"type": "object"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/app/chat/create": {
                "post": {
                    "tags": ["聊天功能"],
                    "summary": "创建会话",
                    "description": "创建新的聊天会话",
                    "security": [{"bearerAuth": []}],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "session_name": {"type": "string", "description": "会话名称"},
                                        "agent_id": {"type": "string", "description": "AI代理ID"}
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "创建成功",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "code": {"type": "integer"},
                                            "msg": {"type": "string"},
                                            "data": {"type": "object"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/app/chat/createMessage": {
                "post": {
                    "tags": ["聊天功能"],
                    "summary": "发送消息",
                    "description": "给会话新增消息,session_id必须属于登录用户",
                    "security": [{"bearerAuth": []}],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "session_id": {"type": "string", "description": "会话ID"},
                                        "content": {"type": "string", "description": "消息内容"},
                                        "message_type": {"type": "string", "description": "消息类型"}
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "发送成功",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "code": {"type": "integer"},
                                            "msg": {"type": "string"},
                                            "data": {"type": "object"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/app/chat/voiceToText": {
                "post": {
                    "tags": ["聊天功能"],
                    "summary": "语音转文字",
                    "description": "将语音文件转换为文字",
                    "security": [{"bearerAuth": []}],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "multipart/form-data": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "file": {"type": "string", "format": "binary", "description": "语音文件"}
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "转换成功",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "code": {"type": "integer"},
                                            "msg": {"type": "string"},
                                            "data": {"type": "string", "description": "转换后的文字"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            
            # 企业查询相关接口
            "/app/company/search": {
                "get": {
                    "tags": ["企业查询"],
                    "summary": "查询企业列表",
                    "description": "查询企业列表,企查查/天眼查提供的",
                    "security": [{"bearerAuth": []}],
                    "parameters": [
                        {
                            "name": "keyword",
                            "in": "query",
                            "description": "企业名称关键词",
                            "required": True,
                            "schema": {"type": "string"}
                        },
                        {
                            "name": "pageNum",
                            "in": "query",
                            "description": "页码",
                            "required": False,
                            "schema": {"type": "integer", "default": 1}
                        },
                        {
                            "name": "pageSize",
                            "in": "query",
                            "description": "每页数量",
                            "required": False,
                            "schema": {"type": "integer", "default": 10}
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "查询成功",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "code": {"type": "integer"},
                                            "msg": {"type": "string"},
                                            "data": {"type": "object"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/app/company/createReport": {
                "post": {
                    "tags": ["企业查询"],
                    "summary": "生成企业报告",
                    "description": "生成企业报告,会话ID和消息ID必填其一",
                    "security": [{"bearerAuth": []}],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "company_id": {"type": "string", "description": "企业ID"},
                                        "session_id": {"type": "string", "description": "会话ID"},
                                        "message_id": {"type": "string", "description": "消息ID"}
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "生成成功",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "code": {"type": "integer"},
                                            "msg": {"type": "string"},
                                            "data": {"type": "object"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/app/company/getReport/{report_id}": {
                "get": {
                    "tags": ["企业查询"],
                    "summary": "获取企业报告",
                    "description": "根据报告ID获取企业报告详情",
                    "security": [{"bearerAuth": []}],
                    "parameters": [
                        {
                            "name": "report_id",
                            "in": "path",
                            "description": "报告ID",
                            "required": True,
                            "schema": {"type": "string"}
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "获取成功",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "code": {"type": "integer"},
                                            "msg": {"type": "string"},
                                            "data": {"type": "object"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            
            # 订单管理相关接口
            "/app/order/create": {
                "post": {
                    "tags": ["订单管理"],
                    "summary": "创建订单",
                    "description": "创建新的订单",
                    "security": [{"bearerAuth": []}],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "goods_id": {"type": "string", "description": "商品ID"},
                                        "quantity": {"type": "integer", "description": "数量"},
                                        "total_amount": {"type": "number", "description": "总金额"}
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "创建成功",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "code": {"type": "integer"},
                                            "msg": {"type": "string"},
                                            "data": {"type": "object"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/app/order/query": {
                "get": {
                    "tags": ["订单管理"],
                    "summary": "查询订单",
                    "description": "查询用户订单列表",
                    "security": [{"bearerAuth": []}],
                    "parameters": [
                        {
                            "name": "pageNum",
                            "in": "query",
                            "description": "页码",
                            "required": False,
                            "schema": {"type": "integer", "default": 1}
                        },
                        {
                            "name": "pageSize",
                            "in": "query",
                            "description": "每页数量",
                            "required": False,
                            "schema": {"type": "integer", "default": 10}
                        },
                        {
                            "name": "status",
                            "in": "query",
                            "description": "订单状态",
                            "required": False,
                            "schema": {"type": "string"}
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "查询成功",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "code": {"type": "integer"},
                                            "msg": {"type": "string"},
                                            "data": {"type": "object"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/app/order/pay/{order_id}": {
                "get": {
                    "tags": ["订单管理"],
                    "summary": "去支付",
                    "description": "跳转到支付页面",
                    "security": [{"bearerAuth": []}],
                    "parameters": [
                        {
                            "name": "order_id",
                            "in": "path",
                            "description": "订单ID",
                            "required": True,
                            "schema": {"type": "string"}
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "跳转成功",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "code": {"type": "integer"},
                                            "msg": {"type": "string"},
                                            "data": {"type": "object"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            
            # 法律咨询相关接口
            "/app/law/document/query": {
                "get": {
                    "tags": ["法律咨询"],
                    "summary": "查询文档列表",
                    "description": "查询法律文档列表",
                    "security": [{"bearerAuth": []}],
                    "parameters": [
                        {
                            "name": "pageNum",
                            "in": "query",
                            "description": "页码",
                            "required": False,
                            "schema": {"type": "integer", "default": 1}
                        },
                        {
                            "name": "pageSize",
                            "in": "query",
                            "description": "每页数量",
                            "required": False,
                            "schema": {"type": "integer", "default": 10}
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "查询成功",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "code": {"type": "integer"},
                                            "msg": {"type": "string"},
                                            "data": {"type": "object"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/app/law/document/download": {
                "get": {
                    "tags": ["法律咨询"],
                    "summary": "下载文档",
                    "description": "下载法律文档",
                    "security": [{"bearerAuth": []}],
                    "parameters": [
                        {
                            "name": "document_id",
                            "in": "query",
                            "description": "文档ID",
                            "required": True,
                            "schema": {"type": "string"}
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "下载成功",
                            "content": {
                                "application/octet-stream": {
                                    "schema": {"type": "string", "format": "binary"}
                                }
                            }
                        }
                    }
                }
            },
            
            # AI代理相关接口
            "/app/agent": {
                "get": {
                    "tags": ["AI代理"],
                    "summary": "获取agent列表",
                    "description": "获取可用的AI代理列表",
                    "security": [{"bearerAuth": []}],
                    "responses": {
                        "200": {
                            "description": "获取成功",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "code": {"type": "integer"},
                                            "msg": {"type": "string"},
                                            "data": {"type": "array", "items": {"type": "object"}}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/app/agent/rag/documents/upload": {
                "post": {
                    "tags": ["AI代理"],
                    "summary": "上传文档到知识库",
                    "description": "上传文档到RAG知识库",
                    "security": [{"bearerAuth": []}],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "multipart/form-data": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "file": {"type": "string", "format": "binary", "description": "文档文件"},
                                        "knowledge_base_id": {"type": "string", "description": "知识库ID"},
                                        "file_type": {"type": "string", "description": "文件类型"}
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "上传成功",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "code": {"type": "integer"},
                                            "msg": {"type": "string"},
                                            "data": {"type": "object"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        },
        "components": {
            "securitySchemes": {
                "bearerAuth": {
                    "type": "http",
                    "scheme": "bearer",
                    "bearerFormat": "JWT"
                }
            },
            "schemas": {
                "Error": {
                    "type": "object",
                    "properties": {
                        "code": {"type": "integer", "description": "错误码"},
                        "msg": {"type": "string", "description": "错误信息"},
                        "data": {"type": "object", "description": "错误数据"}
                    }
                },
                "Success": {
                    "type": "object",
                    "properties": {
                        "code": {"type": "integer", "description": "成功码"},
                        "msg": {"type": "string", "description": "成功信息"},
                        "data": {"type": "object", "description": "返回数据"}
                    }
                }
            }
        },
        "security": [
            {
                "bearerAuth": []
            }
        ]
    }
    
    return api_docs

def generate_html_docs(openapi_spec):
    """生成HTML文档"""
    html_content = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{openapi_spec.get('info', {}).get('title', '小程序API')} - 接口文档</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.9.0/swagger-ui.css">
    <style>
        body {{ margin: 0; padding: 0; }}
        .swagger-ui {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }}
        .swagger-ui .topbar {{ display: none; }}
        .swagger-ui .info {{ margin: 20px 0; }}
        .swagger-ui .info .title {{ font-size: 36px; color: #3b4151; }}
        .swagger-ui .info .description {{ font-size: 16px; line-height: 1.6; }}
        .swagger-ui .scheme-container {{ background: #f8f9fa; padding: 20px; margin: 20px 0; border-radius: 8px; }}
    </style>
</head>
<body>
    <div id="swagger-ui"></div>
    
    <script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.9.0/swagger-ui-bundle.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.9.0/swagger-ui-standalone-preset.js"></script>
    <script>
        window.onload = function() {{
            const ui = SwaggerUIBundle({{
                spec: {json.dumps(openapi_spec, ensure_ascii=False)},
                dom_id: '#swagger-ui',
                deepLinking: true,
                presets: [
                    SwaggerUIBundle.presets.apis,
                    SwaggerUIStandalonePreset
                ],
                plugins: [
                    SwaggerUIBundle.plugins.DownloadUrl
                ],
                layout: "StandaloneLayout",
                docExpansion: "list",
                defaultModelsExpandDepth: 1,
                defaultModelExpandDepth: 1,
                displayRequestDuration: true,
                filter: true,
                showExtensions: true,
                showCommonExtensions: true,
                tryItOutEnabled: true,
                requestInterceptor: function(request) {{
                    // 添加认证头等
                    return request;
                }},
                responseInterceptor: function(response) {{
                    // 响应拦截器
                    return response;
                }}
            }});
        }};
    </script>
</body>
</html>
    """
    
    return html_content

def generate_markdown_docs(openapi_spec):
    """生成Markdown文档"""
    markdown_content = f"""# {openapi_spec['info']['title']}

## 系统概述
{openapi_spec['info']['description']}

## 接口列表

"""
    
    # 按标签分组生成接口列表
    paths_by_tag = {}
    for path, methods in openapi_spec['paths'].items():
        for method, details in methods.items():
            if method.upper() in ["GET", "POST", "PUT", "DELETE", "PATCH"]:
                tags = details.get("tags", ["未分类"])
                for tag in tags:
                    if tag not in paths_by_tag:
                        paths_by_tag[tag] = []
                    paths_by_tag[tag].append({
                        "path": path,
                        "method": method.upper(),
                        "summary": details.get("summary", ""),
                        "description": details.get("description", ""),
                        "parameters": details.get("parameters", []),
                        "requestBody": details.get("requestBody"),
                        "responses": details.get("responses", {})
                    })
    
    for tag, paths in paths_by_tag.items():
        markdown_content += f"## {tag}\n\n"
        for api in paths:
            markdown_content += f"### {api['method']} {api['path']}\n\n"
            if api['summary']:
                markdown_content += f"**接口描述**: {api['summary']}\n\n"
            if api['description']:
                markdown_content += f"**详细说明**: {api['description']}\n\n"
            
            # 参数信息
            if api['parameters']:
                markdown_content += "**请求参数**:\n\n"
                markdown_content += "| 参数名 | 位置 | 类型 | 必填 | 描述 |\n"
                markdown_content += "|--------|------|------|------|------|\n"
                for param in api['parameters']:
                    param_type = param.get('schema', {}).get('type', 'string')
                    required = "是" if param.get('required', False) else "否"
                    markdown_content += f"| {param['name']} | {param['in']} | {param_type} | {required} | {param.get('description', '')} |\n"
                markdown_content += "\n"
            
            # 请求体信息
            if api['requestBody']:
                markdown_content += "**请求体**:\n\n"
                if api['requestBody'].get('required'):
                    markdown_content += "必填参数\n\n"
                markdown_content += "\n"
            
            # 响应信息
            if api['responses']:
                markdown_content += "**响应**:\n\n"
                for status_code, response in api['responses'].items():
                    markdown_content += f"- {status_code}: {response.get('description', '')}\n"
                markdown_content += "\n"
            
            markdown_content += "---\n\n"
    
    return markdown_content

def main():
    """主函数"""
    print("=== 生成小程序API文档 ===")
    
    # 创建docs目录
    docs_dir = Path("docs")
    docs_dir.mkdir(exist_ok=True)
    print("✓ 已创建 docs 目录")
    
    # 生成OpenAPI规范
    api_docs = create_miniprogram_api_documentation()
    
    # 保存OpenAPI规范
    openapi_path = docs_dir / "miniprogram_openapi.json"
    with open(openapi_path, "w", encoding="utf-8") as f:
        json.dump(api_docs, f, ensure_ascii=False, indent=2)
    print(f"✓ 已生成 {openapi_path}")
    
    # 生成HTML文档
    html_content = generate_html_docs(api_docs)
    html_path = docs_dir / "miniprogram_api_docs.html"
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"✓ 已生成 {html_path}")
    
    # 生成Markdown文档
    markdown_content = generate_markdown_docs(api_docs)
    md_path = docs_dir / "miniprogram_api_docs.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(markdown_content)
    print(f"✓ 已生成 {md_path}")
    
    print("\n=== 小程序API文档生成完成 ===")
    print("生成的文件:")
    print(f"- {openapi_path}: OpenAPI规范")
    print(f"- {html_path}: 静态HTML文档")
    print(f"- {md_path}: Markdown格式文档")
    print("\n使用方法:")
    print(f"- 在浏览器中打开 {html_path} 查看完整API文档")
    print(f"- 使用 {openapi_path} 导入到其他API文档工具")
    print(f"- 查看 {md_path} 了解API结构")
    print("\n主要功能模块:")
    print("- 用户认证: 微信登录、手机号绑定、用户信息管理")
    print("- 聊天功能: 会话管理、消息收发、语音处理")
    print("- 企业查询: 企业信息查询、报告生成、授权管理")
    print("- 订单管理: 订单创建、支付、商品管理")
    print("- 法律咨询: 文档管理、合同审核、风险分析")
    print("- AI代理: Agent管理、RAG文档阅读")

if __name__ == "__main__":
    main()
