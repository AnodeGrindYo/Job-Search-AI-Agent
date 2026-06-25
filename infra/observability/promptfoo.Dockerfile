FROM node:22-alpine

RUN npm install -g promptfoo

WORKDIR /workspace
EXPOSE 15500

CMD ["promptfoo", "view", "--port", "15500", "--no"]
