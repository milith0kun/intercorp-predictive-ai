# Debian (no Alpine): onnxruntime-node necesita glibc
FROM node:22-bookworm-slim AS build
WORKDIR /app
# no descargar los binarios de GPU
ENV ONNXRUNTIME_NODE_INSTALL_CUDA=skip
COPY package.json package-lock.json ./
RUN npm ci --no-fund --no-audit
COPY . .
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm run build && npm prune --omit=dev

FROM node:22-bookworm-slim
WORKDIR /app
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 PORT=3000 HOSTNAME=0.0.0.0
COPY --from=build /app/package.json /app/next.config.mjs ./
COPY --from=build /app/node_modules ./node_modules
COPY --from=build /app/.next ./.next
COPY --from=build /app/modelo ./modelo
COPY --from=build /app/scripts ./scripts
USER node
EXPOSE 3000
CMD ["node_modules/.bin/next", "start"]
