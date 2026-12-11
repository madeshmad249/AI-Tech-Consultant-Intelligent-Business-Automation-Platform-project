FROM python:3.12-slim

WORKDIR /workspace

COPY task1-knowledge-brain/requirements.txt /workspace/task1-knowledge-brain/requirements.txt
RUN pip install --no-cache-dir -r /workspace/task1-knowledge-brain/requirements.txt

COPY shared /workspace/shared
COPY task1-knowledge-brain /workspace/task1-knowledge-brain

WORKDIR /workspace/task1-knowledge-brain
ENV PYTHONPATH=/workspace:/workspace/task1-knowledge-brain

EXPOSE 8001
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
