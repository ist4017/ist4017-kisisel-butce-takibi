# 1. aşama: Node ile derleme. Node ve node_modules son imaja girmez.
FROM node:24-alpine AS insa
WORKDIR /uygulama
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# .env.production (VITE_API_URL=/api) derleme sırasında otomatik okunur.
RUN npm run build

# 2. aşama: yalnız derlenmiş statik dosyalar ve nginx.
FROM nginx:1.30-alpine AS servis
COPY --from=insa /uygulama/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
