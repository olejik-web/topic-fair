FROM node:22-slim AS build

WORKDIR /app

# Зависимости отдельным слоем: пересобираются только при изменении lock-файла.
COPY package.json package-lock.json ./
RUN npm ci

COPY . .

# Фронтенд и API живут на одном origin за прокси, поэтому API относительный.
ARG VITE_API_URL=/api
ENV VITE_API_URL=$VITE_API_URL

RUN npm run build

FROM caddy:2-alpine

COPY --from=build /app/dist /srv
COPY Caddyfile /etc/caddy/Caddyfile

EXPOSE 80
