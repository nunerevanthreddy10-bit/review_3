# One container runs the website, the API and the model service.
FROM node:22-bookworm-slim AS website
WORKDIR /app/client
COPY client/package*.json ./
RUN npm ci --no-audit --no-fund
COPY client/ ./
RUN npm run build

FROM python:3.12-slim-bookworm
COPY --from=node:22-bookworm-slim /usr/local/bin/node /usr/local/bin/node
COPY --from=node:22-bookworm-slim /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm
WORKDIR /app
COPY ml-service/requirements.txt ml-service/
RUN pip install --no-cache-dir -r ml-service/requirements.txt
COPY server/package*.json server/
RUN npm --prefix server ci --omit=dev --no-audit --no-fund
COPY package.json ./
COPY scripts/ scripts/
COPY server/ server/
COPY ml-service/ ml-service/
COPY --from=website /app/client/dist client/dist
ENV NODE_ENV=production PYTHON=python ML_URL=http://127.0.0.1:8000
USER nobody
CMD ["node", "scripts/start.mjs"]
