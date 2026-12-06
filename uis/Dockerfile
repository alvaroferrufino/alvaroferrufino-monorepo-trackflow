FROM node:22-alpine

WORKDIR /app
ENV NODE_ENV=development

COPY backoffice /app/backoffice
COPY application /app/application
COPY public /app/public
COPY proxy-server.js /app/proxy-server.js
COPY start.sh /app/start.sh
RUN chmod +x /app/start.sh

EXPOSE 3000 3001
CMD ["sh", "/app/start.sh"]
