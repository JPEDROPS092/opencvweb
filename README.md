# OpenCV Web - Processador de Imagens e Vídeos

Aplicação web para processamento avançado de imagens e vídeos usando OpenCV, Django REST Framework e módulos especializados.

## 📸 Módulos Implementados

### 1. Remoção de Fundo (Background Removal)
- Remoção automática usando rembg, MediaPipe ou GrabCut
- Substituição de fundo por cor sólida ou imagem personalizada
- Refinamento de bordas
- Detecção de pessoas

**Endpoint:** `POST /api/background-removal/<id>/`

### 2. Remoção de Marca d'Água (Watermark Removal)
- Inpainting tradicional (Telea, Navier-Stokes)
- Seleção manual por bounding box
- Detecção automática de áreas claras

**Endpoint:** `POST /api/watermark-removal/<id>/`

### 3. Melhoria de Leitura para OCR
- Correção de perspectiva (deskew)
- Binarização adaptativa
- Melhoria de contraste com CLAHE
- Segmentação de blocos de texto

**Endpoint:** `POST /api/ocr-preprocessing/<id>/`

### 4. Filtros Artísticos Avançados
- Cartoon effect
- Oil painting
- Watercolor
- Pencil sketch
- Pop Art
- Anime style
- Stained glass
- Mosaic

**Endpoint:** `POST /api/artistic-filter/<id>/`

### 5. Processamento Avançado de Vídeos
- Estabilização de vídeo
- Detecção de movimento
- Extração de keyframes
- Redução de ruído temporal
- Correção de cor automática

**Endpoint:** `POST /api/video-stabilization/<id>/`

### 6. Análise e Extração de Dados
- OCR multilíngue (EasyOCR)
- Detecção facial
- Leitura de QR Code e código de barras
- Extração de metadados EXIF
- Análise de qualidade de imagem

**Endpoint:** `POST /api/extract-data/<id>/`

### 7. Editor de Imagens Avançado
- Corte e rotação
- Ajustes de brilho, contraste, saturação
- Correção de olhos vermelhos
- Fusão de imagens
- Remoção de objetos

**Endpoint:** `POST /api/image-editing/<id>/`

## 🚀 Instalação

### Usando Docker (Recomendado)

```bash
# Build da imagem
docker-compose build

# Iniciar containers
docker-compose up -d

# Acessar API
http://localhost:8000/api/
```

### Instalação Manual

```bash
# Instalar dependências do sistema
apt-get install -y libgl1-mesa-glx libglib2.0-0 libsm6 libxrender1 libxext6 ffmpeg

# Instalar dependências Python
pip install -r requirements.txt

# Instalar pacotes adicionais para módulos avançados
pip install rembg mediapipe easyocr face_recognition ultralytics

# Rodar migrações
python manage.py migrate

# Iniciar servidor
python manage.py runserver
```

## 📡 API Endpoints

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| POST | `/api/upload/` | Upload de arquivo |
| GET | `/api/files/` | Lista arquivos |
| GET | `/api/files/<id>/` | Detalhes do arquivo |
| POST | `/api/apply-filter/<id>/<filter>/` | Aplica filtro básico |
| POST | `/api/background-removal/<id>/` | Remove fundo |
| POST | `/api/watermark-removal/<id>/` | Remove marca d'água |
| POST | `/api/ocr-preprocessing/<id>/` | Pré-processa para OCR |
| POST | `/api/artistic-filter/<id>/` | Aplica filtro artístico |
| POST | `/api/video-stabilization/<id>/` | Estabiliza vídeo |
| POST | `/api/extract-data/<id>/` | Extrai dados (OCR, faces, etc.) |
| POST | `/api/image-editing/<id>/` | Edição avançada |
| GET | `/api/tasks/` | Lista tarefas de processamento |

## 📝 Exemplos de Uso

### Remover Fundo
```bash
curl -X POST http://localhost:8000/api/background-removal/1/ \
  -H "Content-Type: application/json" \
  -d '{"method": "auto", "background_color": "255,255,255"}'
```

### Aplicar Filtro Cartoon
```bash
curl -X POST http://localhost:8000/api/artistic-filter/1/ \
  -H "Content-Type: application/json" \
  -d '{"filter": "cartoon"}'
```

### Extrair Texto (OCR)
```bash
curl -X POST http://localhost:8000/api/extract-data/1/ \
  -H "Content-Type: application/json" \
  -d '{"type": "ocr", "languages": ["en", "pt"]}'
```

## 🛠️ Tecnologias

- **Backend:** Django 4.2 + Django REST Framework
- **Processamento:** OpenCV, NumPy, PIL
- **ML/AI:** MediaPipe, YOLOv8, EasyOCR, face_recognition
- **Container:** Docker, Docker Compose

## 📄 Licença

MIT License
