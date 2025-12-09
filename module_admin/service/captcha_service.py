import base64
import io
import os
import random
import string

from PIL import Image, ImageDraw, ImageFont


class CaptchaService:
    """
    验证码模块服务层
    """

    @classmethod
    async def create_captcha_image_service(cls):
        # 创建空白图像
        image = Image.new('RGB', (160, 60), color='#EAEAEA')

        # 创建绘图对象
        draw = ImageDraw.Draw(image)

        # 设置字体
        font = ImageFont.truetype(os.path.join(os.path.abspath(os.getcwd()), 'assets', 'font', 'Arial.ttf'), size=30)

        # 生成两个0-9之间的随机整数
        num1 = random.randint(0, 9)
        num2 = random.randint(0, 9)
        # 从运算符列表中随机选择一个
        operational_character_list = ['+', '-', '*']
        operational_character = random.choice(operational_character_list)
        # 根据选择的运算符进行计算
        if operational_character == '+':
            result = num1 + num2
        elif operational_character == '-':
            result = num1 - num2
        else:
            result = num1 * num2
        # 绘制文本
        text = f'{num1} {operational_character} {num2} = ?'
        draw.text((25, 15), text, fill='blue', font=font)

        # 将图像数据保存到内存中
        buffer = io.BytesIO()
        image.save(buffer, format='PNG')

        # 将图像数据转换为base64字符串
        base64_string = base64.b64encode(buffer.getvalue()).decode()

        return [base64_string, result]


class AntherCaptchaService:

    @classmethod
    async def create_captcha_image_service(cls, width=160, height=60, font_size=35):

        chars = string.ascii_letters + string.digits  # 验证码字符集合
        bg_color = (255, 255, 255)  # 图片背景颜色
        line_color = (random.randint(0, 128), random.randint(0, 128), random.randint(0, 128))  # 干扰线颜色
        dot_color = (random.randint(0, 128), random.randint(0, 128), random.randint(0, 128))  # 干扰点颜色
        font_color = (random.randint(0, 128), random.randint(0, 128), random.randint(0, 128))  # 字体颜色

        captcha_text = ''.join(random.choice(chars) for _ in range(4))  # 随机生成验证码文本
        image = Image.new('RGB', (width, height), bg_color)  # 创建RGB模式的空白图片
        draw = ImageDraw.Draw(image)  # 创建可在图像上绘图的对象

        font = ImageFont.load_default().font_variant(size=font_size)  # 加载默认字体并调整大小

        # 绘制干扰线
        for i in range(5):
            x1 = random.randint(0, width)
            y1 = random.randint(0, height)
            x2 = random.randint(0, width)
            y2 = random.randint(0, height)
            draw.line((x1, y1, x2, y2), fill=line_color, width=3)

        # 绘制干扰点
        for i in range(200):
            x = random.randint(0, width)
            y = random.randint(0, height)
            draw.point((x, y), fill=dot_color)

        # 绘制验证码文字，包括阴影效果
        for i, char in enumerate(captcha_text):
            shadow_offset = random.randint(0, 3)
            shadow_color = (0, 0, 0)
            draw.text((10 + i * 30 + shadow_offset, 5 + shadow_offset), char, font=font,
                      fill=shadow_color)  # 绘制阴影效果的文字
            draw.text((10 + i * 30, 5), char, font=font, fill=font_color)  # 绘制文字

        buffer = io.BytesIO()
        image.save(buffer, format='PNG')

        # 将图像数据转换为base64字符串
        base64_string = base64.b64encode(buffer.getvalue()).decode()

        return [base64_string, captcha_text]
