FROM node:24-bookworm-slim AS builder
WORKDIR /srv
ENV NEXT_TELEMETRY_DISABLED=1 CM_API_URL=http://engine:8123
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY tsconfig.json postcss.config.mjs next.config.ts ./
COPY app ./app
COPY apps/web ./apps/web
COPY public ./public
COPY scripts ./scripts
RUN CM_STANDALONE=1 npm run build
FROM node:24-bookworm-slim
WORKDIR /srv
ENV NODE_ENV=production HOSTNAME=0.0.0.0 PORT=3000 NEXT_TELEMETRY_DISABLED=1 CM_API_URL=http://engine:8123
COPY --from=builder --chown=node:node /srv/.next/standalone ./
COPY --from=builder --chown=node:node /srv/.next/static ./.next/static
COPY --from=builder --chown=node:node /srv/public ./public
USER node
EXPOSE 3000
CMD ["node","server.js"]
