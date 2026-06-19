# 多模态智能体 - Dockerfile
# 构建: docker build -t multimodal-agent .
# 运行: docker run -p 8000:8000 -p 7860:7860 --env-file .env multimodal-agent

FROM python:3.11-slim

WORKDIR /app

# 系统依赖（Whisper 需要 ffmpeg）
RUN apt-get update && apt-get install -y --no-install-recommends \
        ffmpeg \
        gcc \
        g++ \
        && rm -rf /var/lib/apt/lists/*

# 先装依赖（利用 Docker 缓存）
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制代码
COPY . .

# 数据目录
RUN mkdir -p data/sample_images data/audio data/memory_db

# 默认端口（API）
EXPOSE 8000

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# 启动脚本
CMD ["python", "main.py", "api"]