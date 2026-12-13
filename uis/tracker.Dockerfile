FROM node:22-alpine

WORKDIR /app/talent-pipeline-tracker
COPY talent-pipeline-tracker/package.json talent-pipeline-tracker/package-lock.json ./
RUN npm ci
WORKDIR /app
COPY talent-pipeline-tracker/tracker-proxy-server.js /app/proxy-server.js
COPY talent-pipeline-tracker/tracker-start.sh /app/talent-pipeline-tracker/tracker-start.sh
RUN chmod +x /app/talent-pipeline-tracker/tracker-start.sh

EXPOSE 3002
CMD ["sh", "/app/talent-pipeline-tracker/tracker-start.sh"]
