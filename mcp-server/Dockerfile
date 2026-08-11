FROM node:20-slim AS build
WORKDIR /app
COPY package.json tsconfig.base.json ./
COPY sdk/package.json sdk/package.json
COPY mcp-server/package.json mcp-server/package.json
RUN npm install
COPY sdk/ sdk/
COPY mcp-server/ mcp-server/
RUN npm run build -w sdk
RUN npm run build -w mcp-server

FROM node:20-slim
WORKDIR /app
COPY --from=build /app/node_modules ./node_modules
COPY --from=build /app/sdk ./sdk
COPY --from=build /app/mcp-server/dist ./mcp-server/dist
COPY --from=build /app/mcp-server/package.json ./mcp-server/package.json
ENV PORT=8080
ENV HOST=0.0.0.0
EXPOSE 8080
CMD ["node", "mcp-server/dist/index.js"]
