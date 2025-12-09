from datetime import datetime, timezone, timedelta
import time

# 时间戳转日期字符串
def timestamp_to_date_str(timestamp: int, format: str = "%Y-%m-%d %H:%M:%S"):
    if timestamp:
        count = get_int_digits(timestamp)
        if count == 10:
            dt = datetime.fromtimestamp(timestamp)
        elif count == 13:
            # 转秒级（注意：使用 // 避免浮点数）
            dt = datetime.fromtimestamp(timestamp // 1000)
        elif count > 10 and count < 13:
            dt = datetime.fromtimestamp(int(str(timestamp)[:10]))
        else:
            return ""
        return dt.strftime(format)

    return ""

# 获得日期对应字符串
def to_date_str(dt: datetime, format: str = "%Y-%m-%d %H:%M:%S"):
    if dt:
        return dt.strftime(format)
    return ""

# 判断int类型长度
def get_int_digits(num: int) -> int:
    if num == 0:
        return 1  # 0 是 1 位数字
    # 负数取绝对值后转字符串，统计长度
    return len(str(abs(num)))

def object_format_datetime(obj):
    """
    :param obj: 输入一个对象
    :return:对目标对象所有datetime类型的属性格式化
    """
    for attr in dir(obj):
        value = getattr(obj, attr)
        if isinstance(value, datetime):
            setattr(obj, attr, value.strftime("%Y-%m-%d %H:%M:%S"))
    return obj


def format_datetime(date: datetime):
    """
    :param date: 时间
    :return: 字符串
    """
    return date.strftime('%Y-%m-%d %H:%M:%S')


def list_format_datetime(lst):
    """
    :param lst: 输入一个嵌套对象的列表
    :return: 对目标列表中所有对象的datetime类型的属性格式化
    """
    for obj in lst:
        for attr in dir(obj):
            value = getattr(obj, attr)
            if isinstance(value, datetime):
                setattr(obj, attr, value.strftime('%Y-%m-%d %H:%M:%S'))
    return lst


def format_datetime_dict_list(dicts):
    """
    递归遍历嵌套字典，并将 datetime 值转换为字符串格式

    :param dicts: 输入一个嵌套字典的列表
    :return: 对目标列表中所有字典的datetime类型的属性格式化
    """
    result = []

    for item in dicts:
        new_item = {}
        for k, v in item.items():
            if isinstance(v, dict):
                # 递归遍历子字典
                new_item[k] = format_datetime_dict_list([v])[0]
            elif isinstance(v, datetime):
                # 如果值是 datetime 类型，则格式化为字符串
                new_item[k] = v.strftime('%Y-%m-%d %H:%M:%S')
            else:
                # 否则保留原始值
                new_item[k] = v
        result.append(new_item)

    return result


def format_rfc3339_cn(timedelay:timedelta=None) -> str:
    # 获取带时区的时间
    tz_cn = timezone(timedelta(hours=8))  # 或 pytz.timezone('Asia/Shanghai')
    dt = datetime.now(tz_cn)
    if timedelay:
        dt += timedelay
    # 格式化为 RFC3339（保留毫秒）
    return dt.isoformat(timespec='seconds')
if __name__ == '__main__':
    print(format_rfc3339_cn(timedelta(minutes=15)))