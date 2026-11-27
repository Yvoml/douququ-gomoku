# 电子斗蛐蛐 · 五子棋竞技场 — 生产镜像
FROM python:3.11-slim

WORKDIR /app

# 先装依赖层（利用构建缓存）
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 应用代码
COPY gomoku/ ./gomoku/
COPY static/ ./static/
COPY tests/ ./tests/
COPY app.py .

# 数据目录（SQLite 持久化挂载点）
RUN mkdir -p /app/data
VOLUME ["/app/data"]

EXPOSE 5000
ENV PORT=5000 HOST=0.0.0.0

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s \
  CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:5000/api/health')" || exit 1

CMD ["python", "app.py"]
