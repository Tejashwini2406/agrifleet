FROM node:22-alpine

WORKDIR /app

COPY package*.json ./

# Upgrade npm first (as suggested by npm warnings)
RUN npm install -g npm@11.6.2

RUN npm install

COPY . .

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]

EXPOSE 3000


