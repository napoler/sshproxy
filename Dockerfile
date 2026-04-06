# SSHProxy Docker Image
FROM python:3.9-slim

# 安装 PyQt5 无头模式所需的系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    libxcb-xinerama0 \
    libxkbcommon-x11-0 \
    libglib2.0-0 \
    libffi-dev \
    libcairo2 \
    libpango-1.0-0 \
    libgdk-pixbuf-xlib-2.0-0 \
    libatk1.0-0 \
    libxcursor1 \
    libxcomposite1 \
    libxdamage1 \
    libxrandr2 \
    libx11-6 \
    libxext6 \
    libxfixes3 \
    libxi6 \
    libxinerama1 \
    libxrender1 \
    x11-utils \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 复制依赖文件
COPY requirements.txt .

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY src/ ./src/
COPY main.py .
# 创建config目录（确保应用可写）
RUN mkdir -p /app/config

# 设置环境变量 - 无头模式
ENV QT_QPA_PLATFORM=offscreen
ENV DISPLAY=
# 立即输出Python stdout/stderr（不被缓冲）
ENV PYTHONUNBUFFERED=1

# 默认运行无 GUI 模式，DEBUG级别日志
CMD ["python", "main.py", "--no-gui", "--auto-start", "--log-level", "DEBUG"]
