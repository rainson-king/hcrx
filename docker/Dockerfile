# -------------------------- 阶段1：基础镜像 + 系统依赖（不常变，优先缓存） --------------------------
FROM python:3.11.11-slim AS base

# 1. 替换 Debian 系统源为阿里源（解决 apt-get update 慢的问题）
RUN sed -i s@/deb.debian.org/@/mirrors.aliyun.com/@g /etc/apt/sources.list.d/debian.sources \
    && apt-get clean

# 1. 安装系统依赖（libreoffice/unoconv）
RUN apt-get update && apt-get install -y --no-install-recommends libpq5 libreoffice unoconv gcc g++ && rm -rf /var/lib/apt/lists/*

# 2. 设置工作目录
WORKDIR /app

# -------------------------- 阶段2：复制依赖缓存 + 安装依赖（复用Runner缓存） --------------------------
# 继承base阶段
FROM base AS builder

# 1. 复制依赖清单文件
COPY requirements-pg.txt .

# 2. 复制 Runner 缓存的依赖包到容器内
COPY .pip-cache /root/.cache/pip
RUN mkdir -p /root/.cache/pip/wheels && chmod -R 755 /root/.cache/pip

# 3. 安装依赖
RUN pip install --no-index --find-links=/root/.cache/pip/wheels -r requirements-pg.txt \
    || pip install --cache-dir /root/.cache/pip -i https://mirrors.aliyun.com/pypi/simple/ -r requirements-pg.txt

# 4. 单独安装额外的指定版本依赖
RUN pip install sse-starlette==2.2.1 -i https://mirrors.aliyun.com/pypi/simple/
RUN pip install --no-deps volcengine==1.0.179 -i https://mirrors.aliyun.com/pypi/simple/
RUN pip install starlette==0.46.1 -i https://mirrors.aliyun.com/pypi/simple/

# ------------------------------------ 阶段3：复制代码 + 启动 --------------------------------------
FROM base AS final

# 1. 从builder阶段复制已安装的依赖
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# 2. 最后复制项目代码
COPY . /app

# 3. 暴露端口
EXPOSE 9099

# 4. 启动命令
CMD ["python", "app.py", "--env=dev"]