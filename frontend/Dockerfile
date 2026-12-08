# Frontend: build estático (Vite) servido por um nginx sem root. O proxy da frente
# (infra/nginx/nginx.conf) repassa /app/ para cá, com TLS, cabeçalhos de segurança e cache.
# Alpine aqui só compila e serve arquivos estáticos; a regra "nunca Alpine" é do backend
# (musl quebra Polars, NumPy e Julia).

# Estágio 1: build (Node 22)
FROM node:22-alpine AS builder
WORKDIR /app
COPY package.json package-lock.json ./
# Instalação reprodutível a partir do lock versionado
RUN npm ci --no-audit --no-fund
COPY . .
RUN npm run build

# Estágio 2: estáticos (nginx sem privilégios: usuário 101, porta 8080)
FROM nginxinc/nginx-unprivileged:alpine-slim
COPY --chown=root:root nginx-spa.conf /etc/nginx/conf.d/default.conf
COPY --from=builder --chown=root:root /app/dist /usr/share/nginx/html
EXPOSE 8080
