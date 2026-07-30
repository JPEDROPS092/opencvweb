# README Docker - OpenCV Web

## 🐳 Executando com Docker Compose

### Pré-requisitos
- Docker instalado (versão 20.10+)
- Docker Compose instalado (versão 2.0+)

### Iniciando os Serviços

```bash
# Na raiz do projeto
docker-compose up --build
```

### Acessando a Aplicação

- **Frontend Vue.js**: http://localhost:8080
- **Backend Django API**: http://localhost:8000
- **API Root**: http://localhost:8000/api/

### Comandos Úteis

```bash
# Iniciar em segundo plano
docker-compose up -d --build

# Parar os serviços
docker-compose down

# Parar e remover volumes (limpa dados persistentes)
docker-compose down -v

# Ver logs
docker-compose logs -f

# Ver logs de um serviço específico
docker-compose logs -f backend
docker-compose logs -f frontend

# Executar comandos no container backend
docker-compose exec backend python manage.py migrate
docker-compose exec backend python manage.py createsuperuser

# Reiniciar um serviço
docker-compose restart backend

# Reconstruir apenas um serviço
docker-compose build backend
docker-compose build frontend
```

## 📁 Estrutura dos Containers

### Backend (edteti-backend)
- **Imagem**: Python 3.10-slim
- **Porta**: 8000
- **Volumes**:
  - `./backend/edteti_project:/app` - Código fonte
  - `backend_media:/app/media` - Mídia persistente
  - `backend_static:/app/staticfiles` - Arquivos estáticos

### Frontend (edteti-frontend)
- **Imagem**: Node 18-alpine
- **Porta**: 8080
- **Volumes**:
  - `./frontend/src:/app/src` - Código fonte (hot reload)
  - `./frontend/public:/app/public` - Assets públicos

## 🔧 Configurações

### Variáveis de Ambiente

#### Backend
- `DEBUG=True`
- `DJANGO_SETTINGS_MODULE=edteti_project.settings`
- `PYTHONUNBUFFERED=1`

#### Frontend
- `NODE_ENV=development`
- `VUE_APP_API_URL=http://localhost:8000`

## 🚨 Solução de Problemas

### Erro de porta já em uso
```bash
# Libere as portas 8000 e 8080
sudo lsof -ti:8000 | xargs kill -9
sudo lsof -ti:8080 | xargs kill -9
```

### Container não inicia
```bash
# Rebuild completo
docker-compose down -v
docker-compose build --no-cache
docker-compose up
```

### Erros de dependência no backend
```bash
# Acesse o container e reinstale
docker-compose exec backend pip install -r requirements.txt --upgrade
```

## 📦 Volumes Persistentes

Os seguintes volumes são criados para persistência de dados:
- `backend_media`: Armazena uploads e arquivos processados
- `backend_static`: Armazena arquivos estáticos coletados

## 🔄 Hot Reload

Ambos os serviços suportam hot reload:
- Alterações no código Django são recarregadas automaticamente
- Alterações no código Vue.js são recarregadas automaticamente

Basta editar os arquivos na sua máquina e as mudanças serão refletidas nos containers.
