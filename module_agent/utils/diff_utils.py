import difflib
import traceback


async def parse_change_string(change_str):
    result = []
    i = 0
    n = len(change_str)
    while i < n:
        # 跳过空格
        if change_str[i] == ' ':
            i += 1
            continue
        # 确定当前变更类型和起始位置
        char_type = change_str[i]
        start = i
        # 计算连续相同字符的长度
        count = 0
        while i < n and change_str[i] == char_type:
            count += 1
            i += 1
        # 添加到结果列表
        result.append([0 if char_type == "-" else 1, start, count])

    return result


class LineInfo:
    left = ""
    left_line = 0
    right = ""
    right_line = 0
    left_change = ""
    right_change = ""
    left_index = []
    right_index = []
    """
    00 无变动 0
    01 新增   1
    10 删除   2
    11 修改   3
    """
    type = 0

    def __init__(self, l_l, r_l):
        self.left_line = l_l
        self.right_line = r_l

    async def apply_line(self, line):
        if line.startswith("- "):
            self.left_line+=1
            self.left = line[2:]
            self.type = self.type | 0b10
            return
        if line.startswith("+ "):
            self.right_line += 1
            self.right = line[2:]
            self.type = self.type | 0b01
            return
        if line.startswith("? "):
            if self.left_change:
                self.right_change = line[2:-1]
                self.right_index = await parse_change_string(self.right_change)
                self.type = self.type | 0b10
            else:
                self.left_change = line[2:-1]
                self.left_index = await parse_change_string(self.left_change)
                self.type = self.type | 0b01
            return
        if line.startswith("  "):
            self.left_line += 1
            self.right_line += 1
            self.left = line[2:]
            self.right = line[2:]
            self.left_change = ""
            self.right_change = ""
            self.left_index = []
            self.right_index = []
            return

    def __dict__(self):
        return {
            "left": self.left,
            "right": self.right,
            "left_change": self.left_change,
            "right_change": self.right_change,
            "left_index": self.left_index,
            "right_index": self.right_index,
            "type": self.type,
            "left_line": self.left_line,
            "right_line": self.right_line
        }


async def diff_context(content1, content2):
    differ = difflib.Differ()
    diff = differ.compare(content1.splitlines(), content2.splitlines())
    diff_list = list(diff)
    diff_result="\n".join(diff_list)
    result = []
    line_info= LineInfo(0, 0)
    for line in diff_list:
        start_new = False
        if line.startswith("- "):
            start_new = True
        if line.startswith("+ "):
            if line_info.right:
                start_new = True
        if line.startswith("  "):
            start_new = True
        if start_new:
            result.append(line_info.__dict__())
            line_info = LineInfo(line_info.left_line,line_info.right_line)
        await line_info.apply_line(line)
    result.append(line_info.__dict__())
    return diff_result,result
