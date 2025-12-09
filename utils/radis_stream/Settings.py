from typing import Optional


class Settings():
    # Redis配置
    redis_url: str = "redis://localhost:6379/2"  # Redis连接URL
    redis_password: Optional[str] = None  # Redis密码
    redis_max_connections: int = 20  # Redis最大连接数

    # Stream配置
    stream_name: str = "backend:messages"  # Stream名称
    dead_letter_stream: str = "backend:dead_letters"  # 死信队列名称
    consumer_group: str = "message_processors_backend"  # 消费者组名称

    # 消费者配置
    consumer_id: str = "default_consumer"  # 消费者ID
    batch_size: int = 10  # 每次消费的消息数量
    block_time_ms: int = 5000  # 消费者阻塞时间
    max_retry_count: int = 3  # 最大重试次数
    retry_delay_base: int = 2  # 指数退避基数


settings_redis = Settings()
