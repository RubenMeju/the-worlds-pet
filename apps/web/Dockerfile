# Construir desde la raíz del repo:
#   docker build -f apps/web/Dockerfile -t worlds-pet-web .
FROM node:24-bookworm-slim AS builder
WORKDIR /repo
RUN corepack enable
COPY package.json pnpm-workspace.yaml pnpm-lock.yaml ./
COPY apps/web/package.json apps/web/package.json
RUN pnpm install --frozen-lockfile --filter @worldspet/web...
COPY apps/web apps/web
# En producción el frontend llama a la API en el mismo origen (Caddy hace proxy).
ARG VITE_API_URL=""
ENV VITE_API_URL=$VITE_API_URL
RUN pnpm --filter @worldspet/web run build

# Imagen final: Caddy sirve el estático y hace proxy de /api y /health al backend.
FROM caddy:2-alpine
COPY Caddyfile /etc/caddy/Caddyfile
COPY --from=builder /repo/apps/web/dist /srv
EXPOSE 80 443
