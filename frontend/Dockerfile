FROM node:20

WORKDIR /app

COPY package.json yarn.lock ./
RUN yarn install --frozen-lockfile

COPY . .

RUN yarn build

# Default image command serves the production build.
# docker-compose.yml intentionally overrides this with the Vite dev server.
CMD ["yarn", "preview", "--host", "0.0.0.0"]
