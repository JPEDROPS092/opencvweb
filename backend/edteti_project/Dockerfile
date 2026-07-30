# Dockerfile para Backend Django
FROM python:3.10-slim

WORKDIR /app

# Instala dependências do sistema
RUN apt-get update && apt-get install -y \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copia requirements.txt primeiro para cache
COPY requirements.txt .

# Instala dependências Python
RUN pip install --no-cache-dir -r requirements.txt

# Copia o código da aplicação
COPY . .

# Expõe a porta do Django
EXPOSE 8000

# Comando padrão será sobrescrito pelo docker-compose
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
