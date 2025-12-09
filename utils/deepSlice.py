from typing import Any, Dict, List, Union, Tuple
import copy


def slice_arrays_in_depth(
        data: Union[Dict[str, Any], List[Any]],
        range: List[int],
        max_depth: int = 3,
        current_depth: int = 1
) -> Union[Dict[str, Any], List[Any]]:
    """
    递归地遍历对象或数组，对指定深度内的数组进行切片操作。

    Args:
        data: 要处理的输入对象或数组
        range: 一个包含两个元素的元组 (start_index, end_index)，
               用于 list.slice。start_index 包含在内，end_index 不包含。
        max_depth: 要下钻的最大层数。只有深度小于或等于 max_depth 的数组会被切片。
        current_depth: 当前递归的深度（内部使用）

    Returns:
        处理后的新对象或数组

    Raises:
        ValueError: 如果 range 参数格式不正确
    """
    # 验证 range 参数
    if (not isinstance(range, (list, tuple)) or
            len(range) != 2 or
            not all(isinstance(x, int) for x in range)):
        raise ValueError('range 参数必须是一个包含两个整数的元组 (start_index, end_index)。')

    start_index, end_index = range

    if isinstance(data, list):
        # 处理数组
        if current_depth <= max_depth:
            # 在最大深度内，进行切片
            return data[start_index:end_index]
        else:
            # 超过最大深度，返回完整副本
            return data.copy()

    elif isinstance(data, dict):
        # 处理字典对象
        if current_depth > max_depth:
            return data.copy()

        new_data = {}
        for key, value in data.items():
            new_data[key] = slice_arrays_in_depth(
                value,
                range,
                max_depth,
                current_depth + 1
            )
        return new_data

    else:
        # 基本数据类型，直接返回
        return data


# 更优化的版本，支持更多数据类型和边界情况
def slice_arrays_in_depth_advanced(
        data: Any,
        range: Tuple[int, int],
        max_depth: int = 3,
        current_depth: int = 1
) -> Any:
    """
    递归地遍历对象或数组，对指定深度内的数组进行切片操作（增强版）

    Args:
        data: 要处理的输入数据（支持多种类型）
        range: 切片范围 (start_index, end_index)
        max_depth: 最大递归深度
        current_depth: 当前深度

    Returns:
        处理后的数据
    """
    # 参数验证
    if not isinstance(range, (list, tuple)) or len(range) != 2:
        raise ValueError('range 参数必须是一个包含两个整数的元组')

    start_index, end_index = range
    if not all(isinstance(x, int) for x in range):
        raise ValueError('range 参数中的元素必须是整数')

    # 处理列表
    if isinstance(data, list):
        if current_depth <= max_depth:
            # 处理边界情况
            start = max(0, min(start_index, len(data)))
            end = max(start, min(end_index, len(data)))
            return data[start:end]
        else:
            return data.copy()

    # 处理字典
    elif isinstance(data, dict):
        if current_depth > max_depth:
            return data.copy()

        result = {}
        for key, value in data.items():
            result[key] = slice_arrays_in_depth_advanced(
                value, range, max_depth, current_depth + 1
            )
        return result

    # 处理其他可迭代对象（如集合、元组等）
    elif hasattr(data, '__iter__') and not isinstance(data, (str, bytes)):
        try:
            # 尝试转换为列表处理
            data_list = list(data)
            if current_depth <= max_depth:
                start = max(0, min(start_index, len(data_list)))
                end = max(start, min(end_index, len(data_list)))
                return data_list[start:end]
            else:
                return data_list.copy()
        except:
            # 如果无法转换，直接返回
            return data

    else:
        # 基本数据类型（字符串、数字、None等）
        return data


# 使用示例和测试
def demonstrate_usage():
    """演示函数使用方法"""

    # 测试数据
    test_data = {
        "level1_array": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
        "level1_object": {
            "level2_array": ["a", "b", "c", "d", "e"],
            "level2_number": 42,
            "level2_object": {
                "level3_array": [100, 200, 300, 400, 500],
                "level3_string": "hello"
            }
        },
        "level1_string": "test string"
    }

    print("原始数据:")
    print(test_data)
    print()

    # 测试1: 基本切片
    print("=== 测试1: 基本切片 (max_depth=2) ===")
    result1 = slice_arrays_in_depth(test_data, [1, 4], max_depth=2)
    print("结果:")
    print(result1)
    print()

    # 测试2: 深度限制
    print("=== 测试2: 深度限制 (max_depth=1) ===")
    result2 = slice_arrays_in_depth(test_data, [1, 4], max_depth=1)
    print("结果:")
    print(result2)
    print()

    # 测试3: 边界情况测试
    print("=== 测试3: 边界情况 ===")

    # 超出范围的索引
    result3 = slice_arrays_in_depth(test_data, [5, 15], max_depth=3)
    print("超出范围切片:")
    print(result3)
    print()

    # 空数据
    empty_data = {}
    result4 = slice_arrays_in_depth(empty_data, [0, 2])
    print("空数据:")
    print(result4)
    print()

    # 纯数组
    array_data = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
    result5 = slice_arrays_in_depth(array_data, [0, 2], max_depth=2)
    print("嵌套数组:")
    print(result5)
    print()


# 性能优化版本（避免深度拷贝）
def slice_arrays_in_depth_optimized(
        data: Any,
        range: Tuple[int, int],
        max_depth: int = 3,
        current_depth: int = 1
) -> Any:
    """
    优化版本：在不需要时避免深度拷贝
    """
    if not isinstance(range, (list, tuple)) or len(range) != 2:
        raise ValueError('range 参数必须是一个包含两个整数的元组')

    start_index, end_index = range

    if isinstance(data, list):
        if current_depth <= max_depth:
            # 只在需要切片时创建新列表
            start = max(0, min(start_index, len(data)))
            end = max(start, min(end_index, len(data)))
            if start == 0 and end == len(data):
                return data  # 不需要切片，直接返回原列表
            return data[start:end]
        else:
            return data  # 超过深度，直接返回原列表（如果不需要修改）

    elif isinstance(data, dict):
        if current_depth > max_depth:
            return data

        # 检查是否需要创建新字典
        needs_processing = False
        for value in data.values():
            if (isinstance(value, (list, dict)) and
                    (current_depth < max_depth or
                     (isinstance(value, list) and current_depth == max_depth))):
                needs_processing = True
                break

        if not needs_processing:
            return data

        # 需要处理子元素
        result = {}
        for key, value in data.items():
            result[key] = slice_arrays_in_depth_optimized(
                value, range, max_depth, current_depth + 1
            )
        return result

    else:
        return data

#
# # 单元测试
# import unittest
#
#
# class TestSliceArraysInDepth(unittest.TestCase):
#     """单元测试类"""
#
#     def test_basic_slice(self):
#         """测试基本切片功能"""
#         data = [1, 2, 3, 4, 5]
#         result = slice_arrays_in_depth(data, [1, 4])
#         self.assertEqual(result, [2, 3, 4])
#
#     def test_nested_objects(self):
#         """测试嵌套对象"""
#         data = {
#             "arr1": [1, 2, 3, 4, 5],
#             "obj1": {
#                 "arr2": [10, 20, 30, 40, 50]
#             }
#         }
#         result = slice_arrays_in_depth(data, [1, 3], max_depth=2)
#         expected = {
#             "arr1": [2, 3],
#             "obj1": {
#                 "arr2": [20, 30]
#             }
#         }
#         self.assertEqual(result, expected)
#
#     def test_depth_limit(self):
#         """测试深度限制"""
#         data = {
#             "level1": {
#                 "level2": {
#                     "level3": [1, 2, 3, 4, 5]
#                 }
#             }
#         }
#         result = slice_arrays_in_depth(data, [1, 3], max_depth=2)
#         # level3 数组应该不会被切片，因为深度限制为2
#         self.assertEqual(result["level1"]["level2"]["level3"], [1, 2, 3, 4, 5])
#
#     def test_invalid_range(self):
#         """测试无效的range参数"""
#         with self.assertRaises(ValueError):
#             slice_arrays_in_depth([1, 2, 3], "invalid")
#
#         with self.assertRaises(ValueError):
#             slice_arrays_in_depth([1, 2, 3], [1, "2"])
#
#
# if __name__ == "__main__":
#     # 运行演示
#     demonstrate_usage()
#
#     # 运行单元测试
#     print("=== 运行单元测试 ===")
#     unittest.main(argv=[''], exit=False, verbosity=2)