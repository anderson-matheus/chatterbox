# Vite 5 requires Node 18+; node:20-alpine is a safe, current LTS base.
FROM node:20-alpine

WORKDIR /app

# Install deps first for layer caching. devDependencies (vitest, testing-library)
# are included so tests can run in-container: `docker compose run --rm frontend npm test`.
COPY package*.json ./
RUN npm install

COPY . .

EXPOSE 5173

# --host binds 0.0.0.0 so the published port maps to a reachable server.
CMD ["npm", "run", "dev", "--", "--host"]
