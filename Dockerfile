# SSHProxy Docker Image
FROM python:3.12-slim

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
COPY static/ ./static/
COPY main.py .
# 创建config目录（确保应用可写）
RUN mkdir -p /app/config

# 设置环境变量 - 无头模式
ENV QT_QPA_PLATFORM=offscreen
ENV DISPLAY=
# 立即输出Python stdout/stderr（不被缓冲）
ENV PYTHONUNBUFFERED=1

# 健康检查 - Web管理界面端口
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8081/api/health')" || exit 1

# 默认运行Web管理模式
CMD ["python", "main.py", "--web-manager", "--web-port", "8081", "--auto-start"]
