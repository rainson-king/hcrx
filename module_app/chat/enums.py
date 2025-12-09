from enum import Enum


class MessageType(Enum):
    PRIVATE = 'private'  # 私聊
    BROADCAST = 'broadcast'  # 广播
    GROUP = 'group'  # 群聊
    KICK = 'kick'  # 踢人
    CONNECT = 'connect'  # 上线
    DISCONNECT = 'disconnect'  # 下线
    REPORT_CLIENT = 'report_client'  # 指令: 上报客户端
    REPORT_CONNECT = 'report_connect'  # 操作: 上报客户端


class ClientType(Enum):
    CUSTOMER = 'customer'  # 客户
    SERVICE = 'service'  # 客服
