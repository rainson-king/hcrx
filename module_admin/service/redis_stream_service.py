import asyncio
from asyncio import CancelledError
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from functools import partial
from typing import AsyncIterator

from utils.log_util import logger


async def un_complate_stream(streams: []):
    logger.info(f"关机删除stream{streams}")
    if streams:
        for stream in streams:
            logger.info(f"关机删除stream:{stream}")
            await force_delete_stream(stream)


async def delete_group(stream, group, delete_s: bool = False):
    from server import redis_instance
    try:
        logger.info(f"删除stream的group:[{stream}],group:[{group}],是否删除stream:{delete_s}")
        await redis_instance.xgroup_destroy(stream, group)
    except:
        pass
    if delete_s:
        try:
            deleted = await delete_stream(stream)
            if deleted:
                from server import buf_down_streams
                if stream in buf_down_streams:
                    buf_down_streams.pop(buf_down_streams.index(stream))
        except:
            pass

@asynccontextmanager
async def write_to_stream(stream_name):
    from server import redis_instance
    """
    将数据写入指定的 Redis Stream。
    :param stream_name: Stream 名称
    """
    from utils.common_util import get_uuid
    buf_group = f"__WRITER__:{get_uuid()}"
    buf_customer = get_uuid()
    logger.info(f"生产者stream,[{stream_name}],创建防删的group,[{buf_group}]")
    await listen_to_stream(stream_name, buf_group, clean_after_lifespan=True)
    # 创建这个消费者主要是为了防止其他线程把这个stream删掉,所以删的时候不能排除__BUF__开头的消费者
    _ = await redis_instance.xreadgroup(buf_group, buf_customer, {stream_name: '>'}, count=1)
    # 不管拿到啥都没关系 证明有这个消费者
    p = partial(redis_instance.xadd, stream_name)
    try:
        await p({"data": "___START___", "send_group": buf_group})
        yield p
        await p({"data": "___END___", "send_group": buf_group})
        await delete_group(stream_name, buf_group, delete_s=True)
    except CancelledError:
        logger.error(f"生产者stream,[{stream_name}],被终止删除group,[{buf_group}]")
        await p({"data": "___END___", "send_group": buf_group})
        await delete_group(stream_name, buf_group, delete_s=True)
        raise
    except Exception as e:
        logger.error(f"生产者stream,[{stream_name}],发生异常删除group,[{buf_group}],{str(e)}")
        await p({"data": "___END___", "send_group": buf_group})
        await delete_group(stream_name, buf_group, delete_s=True)
    finally:
        logger.info(f"生产者stream,[{stream_name}],结束删除group,[{buf_group}]")
        asyncio.create_task(delete_group(stream_name, buf_group, delete_s=True))


async def delete_stream(stream_name) -> bool:
    from server import redis_instance
    """
    删除指定的 Redis Stream。
    :param stream_name: Stream 名称
    """
    info = await redis_instance.xinfo_groups(stream_name)
    logger.info(f"删除stream,[{stream_name}],info:{info}")
    if not info:
        try:
            await redis_instance.delete(stream_name)
            return True
        except Exception as e:
            logger.error(f"删除stream,[{stream_name}],异常,{str(e)}")
        return False
    # 所有不以__BUF__开头的消费者是否都已经消费完
    for group in info:
        if group['name'].startswith('__WRITER__'):
            logger.error(f"删除stream,[{stream_name}],还有生产者,跳过删除,group_name:{group['name']}")
            return False
    if all(group['lag'] == 0 for group in info):
        try:
            await redis_instance.delete(stream_name)
            return True
        except Exception as e:
            logger.error(f"删除stream,[{stream_name}],异常,{str(e)}")
        return False
    logger.error(f"删除stream:{stream_name},有非0消费者,info:{[group for group in info if group['lag'] > 0]}")


async def force_delete_stream(stream_name):
    from server import redis_instance
    """
    强制删除指定的 Redis Stream。
    :param stream_name: Stream 名称
    """
    try:
        await redis_instance.delete(stream_name)
        return True
    except Exception as e:
        logger.error(f"删除stream,[{stream_name}],异常,{str(e)}")
    return False


async def listen_to_stream(stream_name, group_name, clean_after_lifespan=False):
    from server import redis_instance
    try:
        # 创建消费者组，如果不存在
        await redis_instance.xgroup_create(stream_name, group_name, id='0', mkstream=True)
        if clean_after_lifespan:
            from server import buf_down_streams
            buf_down_streams.append(stream_name)
    except Exception as e:
        # 如果组已经存在，则忽略异常
        pass
    try:
        await redis_instance.expireat(stream_name, datetime.now() + timedelta(minutes=30))
    except:
        pass


async def read_from_stream(
        stream_name: str, group_name: str = None, customer_name: str = None, check_stream: bool = True
) -> AsyncIterator['dict']:
    from server import redis_instance
    from utils.common_util import get_uuid
    """
    从指定的 Redis Stream 读取全量数据。
    每个 consumer 可以独立读取所有消息。
    :param stream_name: Stream 名称
    :param group_name: 消费者组名称
    :param consumer_name: 消费者名称
    :return: 返回 Stream 中的所有消息
    """
    if check_stream:
        try:
            info = await redis_instance.xinfo_groups(stream_name)
            if not info:
                logger.info(f"读取stream:[{stream_name}]信息,不存在,返回。")
                return
            if all(group['lag'] == 0 for group in info):
                logger.info(f"读取stream:[{stream_name}]信息,都为0返回")
                return
        except Exception as e:
            logger.error(f"读取stream:[{stream_name}]信息,不存在,返回。{e}")
            return
    customer_name = customer_name or get_uuid()
    group_name = group_name or f"__READER__:{get_uuid()}"
    logger.info(f"读取stream:[{stream_name}],[{group_name}]")
    await listen_to_stream(stream_name, group_name)
    # 用来记录活动的写入 当所有活动的写入都收到了 ___END___才断开
    activated = []
    try:
        while True:
            # 使用 xreadgroup 读取数据
            data = await redis_instance.xreadgroup(group_name, customer_name, {stream_name: '>'}, count=1, block=0)
            if data[0][1][0][1]['data'] == '___START___':
                activated.append(data[0][1][0][1]['send_group'])
                continue
            if data[0][1][0][1]['data'] == '___END___':
                activated.pop(activated.index(data[0][1][0][1]['send_group']))
                if not activated:
                    break
                continue
            yield data[0][1][0][1]
        await delete_group(stream_name, group_name, True)
    except Exception as e:
        logger.error(f"读取stream:[{stream_name}],[{group_name}],消费异常,{str(e)}")
        await delete_group(stream_name, group_name, True)
    finally:
        logger.error(f"读取stream:[{stream_name}],[{group_name}],结束")
        asyncio.create_task(delete_group(stream_name, group_name, True))


async def listen_stop(stream_name):
    from server import redis_instance
    pubsub = redis_instance.pubsub()
    await pubsub.subscribe(stream_name)
    async for message in pubsub.listen():
        if message["type"] == "message":
            logger.info(f"收到断开消息:{stream_name}")
            return
