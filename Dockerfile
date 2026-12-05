FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY pyproject.toml .
COPY src ./src
RUN pip install --no-cache-dir -e .
COPY api ./api
COPY ui ./ui
COPY .streamlit ./.streamlit
COPY eval ./eval
ENV PYTHONUNBUFFERED=1
EXPOSE 8000 8501
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]