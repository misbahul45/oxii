FROM oven/bun:1.4.0 AS bun
FROM ghcr.io/astral-sh/uv:0.8.22 AS uv
FROM node:24-slim AS node
FROM python:3.12-slim

ARG OXII_UID=1000
ARG OXII_GID=1000
RUN apt-get update && apt-get install -y --no-install-recommends bash curl git openssl && rm -rf /var/lib/apt/lists/* && groupadd --gid "$OXII_GID" vscode && useradd --create-home --uid "$OXII_UID" --gid vscode vscode
COPY --from=bun /usr/local/bin/bun /usr/local/bin/bun
COPY --from=uv /uv /uvx /usr/local/bin/
COPY --from=node /usr/local/bin/node /usr/local/bin/node
WORKDIR /workspace
ENV UV_LINK_MODE=copy
