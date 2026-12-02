FROM node:22-slim AS build
WORKDIR /project/platform/web
COPY web/package*.json ./
RUN --mount=type=secret,id=build_ca,target=/run/secrets/build_ca \
    if [ -f /run/secrets/build_ca ]; then export NODE_EXTRA_CA_CERTS=/run/secrets/build_ca; fi; npm ci
COPY web/ ./
COPY api/research_snapshot.json ../api/
COPY research/member05_historical.json research/advanced_validation_summary.json ../research/
ENV CELLSCOPE_API_ORIGIN=http://api:8000
RUN npm run build

FROM node:22-slim
WORKDIR /app
ENV NODE_ENV=production HOSTNAME=0.0.0.0 PORT=3000
COPY --from=build /project/platform/web/.next/standalone ./
COPY --from=build /project/platform/web/.next/static ./.next/static
USER node
EXPOSE 3000
CMD ["node", "server.js"]
