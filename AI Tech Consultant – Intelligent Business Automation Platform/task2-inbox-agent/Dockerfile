FROM node:22-alpine

WORKDIR /app/task2-inbox-agent

COPY task2-inbox-agent/package.json task2-inbox-agent/package-lock.json* ./
RUN npm install

COPY task2-inbox-agent ./

RUN npm run build

EXPOSE 3000
CMD ["npm", "run", "start"]
