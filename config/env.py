import argparse
import os
import sys
from functools import lru_cache
from typing import Literal

from dotenv import load_dotenv
from pydantic_settings import BaseSettings


class AppSettings(BaseSettings):
    """
    应用配置
    """

    app_env: str = 'dev'
    app_name: str = 'RuoYi-FasAPI'
    app_root_path: str = '/dev-api'
    app_host: str = '0.0.0.0'
    app_port: int = 9099
    app_version: str = '1.0.0'
    app_reload: bool = True
    app_ip_location_query: bool = True
    app_same_time_login: bool = True


class JwtSettings(BaseSettings):
    """
    Jwt配置
    """

    jwt_secret_key: str = 'b01c66dc2c58dc6a0aabfe2144256be36226de378bf87f72c0c795dda67f4d55'
    jwt_algorithm: str = 'HS256'
    jwt_expire_minutes: int = 1440
    jwt_redis_expire_minutes: int = 30


class DataBaseSettings(BaseSettings):
    """
    数据库配置
    """

    db_type: Literal['mysql', 'postgresql'] = 'mysql'
    db_host: str = '127.0.0.1'
    db_port: int = 3306
    db_username: str = 'root'
    db_password: str = 'mysqlroot'
    db_database: str = 'ruoyi-fastapi'
    db_echo: bool = True
    db_max_overflow: int = 10
    db_pool_size: int = 50
    db_pool_recycle: int = 3600
    db_pool_timeout: int = 30


class RedisSettings(BaseSettings):
    """
    Redis配置
    """

    redis_host: str = '127.0.0.1'
    redis_port: int = 6379
    redis_username: str = ''
    redis_password: str = ''
    redis_database: int = 2


class WechatSettings(BaseSettings):
    wechat_app_id: str = ''
    wechat_app_secret: str = ''
    wechat_default_avatar: str = ''
    wechat_material_app_id: str = ''
    wechat_material_app_secret: str = ''
    wechat_open_app_id: str = ''
    wechat_open_app_secret: str = ''


class WechatPaySettings(BaseSettings):
    wechat_pay_mchid: str = ''  # 商户号
    wechat_pay_apiv3_key: str = ''  # api v3密钥
    wechat_pay_cert_private_key: str = ''  # 商户API证书 私钥路径
    wechat_pay_cert_serial_no: str = ''  # 商户API证书序列号
    wechat_pay_cert_cache_dir: str = ''  # 商户API证书缓存目录
    wechat_pay_partner_model: bool = False  # 是否使用服务商模式 False直连模式 ,True=服务商模式。
    wechat_pay_request_read_timeout: int = 30
    wechat_pay_request_connect_timeout: int = 10
    wechat_pay_public_key_id: str = ''
    wechat_pay_public_key: str = ''
    wechat_pay_disable: bool = True


class OssSettings(BaseSettings):
    oss_access_key_id: str = ''
    oss_access_key_secret: str = ''
    oss_endpoint: str = ''
    oss_bucket_name: str = ''
    oss_bucket_domain: str = ''
    own_domain: str = ''


class UploadSettings:
    """
    上传配置
    """

    UPLOAD_PREFIX = '/profile'
    UPLOAD_PATH = 'vf_admin/upload_path'
    UPLOAD_MACHINE = 'A'
    DEFAULT_ALLOWED_EXTENSION = [
        # 图片
        'bmp',
        'gif',
        'jpg',
        'jpeg',
        'png',
        # word excel powerpoint
        'doc',
        'docx',
        'xls',
        'xlsx',
        'ppt',
        'pptx',
        'html',
        'htm',
        'txt',
        # 压缩文件
        'rar',
        'zip',
        'gz',
        'bz2',
        # 视频格式
        'mp4',
        'avi',
        'rmvb',
        # pdf
        'pdf',
    ]
    DOWNLOAD_PATH = 'vf_admin/download_path'

    def __init__(self):
        if not os.path.exists(self.UPLOAD_PATH):
            os.makedirs(self.UPLOAD_PATH)
        if not os.path.exists(self.DOWNLOAD_PATH):
            os.makedirs(self.DOWNLOAD_PATH)


class LangfuseSettings(BaseSettings):
    """
    LangFuse 配置
    """
    LANGFUSE_PUBLIC_KEY: str = ""
    LANGFUSE_SECRET_KEY: str = ""
    LANGFUSE_BASE_URL: str = ""


class CachePathConfig:
    """
    缓存目录配置
    """

    PATH = os.path.join(os.path.abspath(os.getcwd()), 'caches')
    PATHSTR = 'caches'


class TianYanChaSettings(BaseSettings):
    """
    天眼查 配置
    """
    TIANYAN_TOKEN: str = ""
    TIANYAN_JUHE_TOKEN: str = ""


class WeiFengQiSettings(BaseSettings):
    """
    微风企配置
    """
    WEIFENGQI_YUAN_SECRET_KEY: str = ""
    WEIFENGQI_YUAN_INTERFACE_CODE: str = ""

    # -------- 微风企报告数据配置 --------
    WEIFENGQI_REPORT_SECRET_KEY: str = ""
    WEIFENGQI_REPORT_INTERFACE_CODE: str = ""


class HuoshanSettings(BaseSettings):
    HUOSHAN_APP_ID: str = ""
    HUOSHAN_TOKEN: str = ""
    HUOSHAN_CLUSTER: str = ""
    HUOSHAN_API_URL: str = ""
    HUOSHAN_UID: str = ""

    HUOSHAN_AK: str = ""
    HUOSHAN_SK: str = ""
    HUOSHAN_HOST: str = "api-knowledgebase.mlp.cn-beijing.volces.com"
    HUOSHAN_CONNECTION_TIMEOUT: int = 30
    HUOSHAN_SOCKET_TIMEOUT: int = 30


class KnowledgeBaseSettings(BaseSettings):
    KNOWLEDGE_BASE_URL: str = ""
    KNOWLEDGE_BASE_TOKEN: str = ""
    KNOWLEDGE_BASE_TIMEOUT: int = 300


class FundsAlertSettings(BaseSettings):
    WEIFENGQI_RPA_URL: str = ""
    WEIFENGQI_APP_URL: str = ""
    TIANYANCHA_PUTONG_URL: str = ""
    TIANYANCHA_JUHE_URL: str = ""
    MORE_YICHANG_URL: str = ""
    WEIFENGQI_RPA_YUJING_ONE_MONEY: int = 0
    WEIFENGQI_APP_YUJING_ONE_MONEY: int = 0
    TIANYANCHA_PUTONG_YUJING_ONE_COUNT: int = 0
    TIANYANCHA_JUHE_YUJING_ONE_COUNT: int = 0
    WEIFENGQI_RPA_YUJING_TWO_MONEY: int = 0
    WEIFENGQI_APP_YUJING_TWO_MONEY: int = 0
    TIANYANCHA_PUTONG_YUJING_TWO_COUNT: int = 0
    TIANYANCHA_JUHE_YUJING_TWO_COUNT: int = 0
    WEIFENGQI_RPA_YUJING_THREE_MONEY: int = 0
    WEIFENGQI_APP_YUJING_THREE_MONEY: int = 0
    TIANYANCHA_PUTONG_YUJING_THREE_COUNT: int = 0
    TIANYANCHA_JUHE_YUJING_THREE_COUNT: int = 0


class NotifyMaskSettings(BaseSettings):
    ACTIVITY_WEBHOOK_URL: str = ""
    PARTNER_WEBHOOK_URL: str = ""


class AppIdSettings(BaseSettings):
    AGENT_FAWU_ID: str = ""


class FYOPENSettings(BaseSettings):
    FYOPEN_APP_ID: str = ""
    FYOPEN_APP_KEY: str = ""
    FYOPEN_APP_SECRET: str = ""
    PRIVATE_KEY: str = ""
    FYOPEN_HOST: str = ""

class RagflowSettings(BaseSettings):
    API_KEY: str = ""
    BASE_URL: str = ""
    EMBEDDING_MODEL: str = ""
    RAGFLOW_FILE_URL: str = ""
    LLM_ID: str = ""


class GetConfig:
    """
    获取配置
    """
    run_env = None
    rancher_env = None

    def __init__(self):
        self.run_env = self.parse_cli_args()
        self.rancher_env = self.get_rancher_env()

    @lru_cache()
    def get_app_config(self):
        """
        获取应用配置
        """
        # 实例化应用配置模型
        return AppSettings()

    @lru_cache()
    def get_jwt_config(self):
        """
        获取Jwt配置
        """
        # 实例化Jwt配置模型
        return JwtSettings()

    @lru_cache()
    def get_database_config(self):
        """
        获取数据库配置
        """
        # 实例化数据库配置模型
        return DataBaseSettings()

    @lru_cache()
    def get_redis_config(self):
        """
        获取Redis配置
        """
        # 实例化Redis配置模型
        return RedisSettings()

    @lru_cache()
    def get_upload_config(self):
        """
        获取数据库配置
        """
        # 实例上传配置
        return UploadSettings()

    @lru_cache()
    def get_wechat_config(self):
        """
        获取微信配置
        """
        # 实例上传配置
        return WechatSettings()

    @lru_cache()
    def get_wechat_pay_config(self):
        """
        获取微信支付配置
        """
        # 实例化微信支付配置
        return WechatPaySettings()

    @lru_cache()
    def get_oss_config(self):
        return OssSettings()

    @lru_cache()
    def get_tianyancha_config(self):
        """
        获取天眼查配置
        """
        # 实例化天眼查配置
        return TianYanChaSettings()

    @lru_cache()
    def get_weifengqi_config(self):
        """
        获取微风企配置
        """
        # 实例化天眼查配置
        return WeiFengQiSettings()

    @lru_cache()
    def get_huoshan_config(self):
        """
        火山引擎配置  文字转语音
        """
        return HuoshanSettings()

    @lru_cache()
    def get_knowledge_base_config(self):
        """
        获取知识库配置
        """
        return KnowledgeBaseSettings()

    @lru_cache()
    def get_funds_alert_config(self):
        """
        获取金额预警配置
        """
        return FundsAlertSettings()

    @lru_cache()
    def get_notify_mask_config(self):
        """
        获取企业微信通知 url
        """
        return NotifyMaskSettings()

    @lru_cache()
    def get_app_id_config(self):
        """
        获取app_id配置
        """
        return AppIdSettings()

    @lru_cache()
    def get_fyopen_config(self):
        """
        获取fyopen配置
        """
        return FYOPENSettings()

    @lru_cache()
    def get_ragflow_config(self):
        """
        获取fyopen配置
        """
        return RagflowSettings()

    @lru_cache()
    def get_lanfuse_config(self):
        """
        获取fyopen配置
        """
        return LangfuseSettings()

    @lru_cache()
    def get_rancher_env(self):
        """
        获取rancher_env配置
        """
        RANCHER_ENV: str = os.environ.get('RANCHER_ENV', '')
        return RANCHER_ENV if RANCHER_ENV else 'dev'

    @staticmethod
    def parse_cli_args():
        """
        解析命令行参数
        """
        if 'uvicorn' in sys.argv[0]:
            # 使用uvicorn启动时，命令行参数需要按照uvicorn的文档进行配置，无法自定义参数
            pass
        else:
            # 使用argparse定义命令行参数
            parser = argparse.ArgumentParser(description='命令行参数')
            parser.add_argument('--env', type=str, default='', help='运行环境')
            # 解析命令行参数
            # args = parser.parse_args()
            args, _ = parser.parse_known_args()
            # 设置环境变量，如果未设置命令行参数，默认APP_ENV为dev
            os.environ['APP_ENV'] = args.env if args.env else 'dev'
        # 读取运行环境
        run_env = os.environ.get('APP_ENV', '')
        # 运行环境未指定时默认加载.env.dev
        env_file = '.env.dev'
        # 运行环境不为空时按命令行参数加载对应.env文件
        if run_env != '':
            env_file = f'.env.{run_env}'
        # 加载配置
        load_dotenv(env_file)
        return run_env


# 实例化获取配置类
get_config = GetConfig()
# 应用配置
AppConfig = get_config.get_app_config()
# Jwt配置
JwtConfig = get_config.get_jwt_config()
# 数据库配置
DataBaseConfig = get_config.get_database_config()
# Redis配置
RedisConfig = get_config.get_redis_config()
# 上传配置
UploadConfig = get_config.get_upload_config()
# 微信配置
WechatConfig = get_config.get_wechat_config()
# oss配置
OssConfig = get_config.get_oss_config()
# 天眼查配置
TianYanChaConfig = get_config.get_tianyancha_config()

# 微信支付配置
WechatPayConfig = get_config.get_wechat_pay_config()

# 微风企配置
WeiFengQiConfig = get_config.get_weifengqi_config()

HuoshanConfig = get_config.get_huoshan_config()

KnowledgeBaseConfig = get_config.get_knowledge_base_config()

FundsAlertConfig = get_config.get_funds_alert_config()

NotifyMaskConfig = get_config.get_notify_mask_config()

AppIdConfig = get_config.get_app_id_config()

FyopenConfig = get_config.get_fyopen_config()

RagflowConfig = get_config.get_ragflow_config()

LangfuseConfig = get_config.get_lanfuse_config()
