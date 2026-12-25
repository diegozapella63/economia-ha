# a base diz aqui de onde partir (1.144.0): o Home Assistant aposentou o build.yaml
# https://developers.home-assistant.io/docs/apps/dockerfile
ARG BUILD_FROM=ghcr.io/home-assistant/base:3.23
FROM ${BUILD_FROM}

RUN apk add --no-cache python3

# /app é só para ler (apparmor.txt): o Python não grava ali as cópias compiladas dele
ENV PYTHONDONTWRITEBYTECODE=1

COPY app /app
# a versão fica só no config.yaml: o servidor lê daqui
COPY config.yaml /app/config.yaml
# as novidades da versão, no Mais › Sobre (novidades.py)
COPY CHANGELOG.md /app/CHANGELOG.md
RUN chmod a+x /app/run.sh

CMD [ "/app/run.sh" ]
