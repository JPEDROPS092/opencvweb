# Dockerfile para Frontend Vue.js
FROM node:18-alpine

WORKDIR /app

# Copia package.json primeiro para cache
COPY package.json ./

# Instala dependências
RUN npm install

# Copia o código da aplicação
COPY . .

# Expõe a porta do Vue.js
EXPOSE 8080

# Comando padrão será sobrescrito pelo docker-compose
CMD ["npm", "run", "serve"]
