FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        python3 \
        python3-tk \
        locales \
        fonts-noto-cjk \
        fonts-noto-color-emoji \
        ca-certificates \
    && locale-gen ja_JP.UTF-8 \
    && rm -rf /var/lib/apt/lists/*

ENV LANG=ja_JP.UTF-8
ENV LANGUAGE=ja_JP:ja
ENV LC_ALL=ja_JP.UTF-8
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY scripts /app/scripts
RUN mkdir -p /app/results

ENTRYPOINT ["python3", "/app/scripts/nasa_tlx_tkinter_app.py"]
