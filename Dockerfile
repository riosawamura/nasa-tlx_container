FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive
ENV TZ=Asia/Tokyo

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        dbus \
        dbus-x11 \
        python3 \
        python3-tk \
        python3-pyqt6 \
        locales \
        tzdata \
        fonts-noto-cjk \
        fonts-noto-color-emoji \
        ca-certificates \
        fcitx5 \
        fcitx5-frontend-qt6 \
        libglib2.0-0 \
        libdbus-1-3 \
        libgl1 \
        libegl1 \
        libfontconfig1 \
        libx11-xcb1 \
        libxrender1 \
        libxi6 \
        libsm6 \
        libice6 \
        libxkbcommon-x11-0 \
        libxcb-cursor0 \
        libxcb-icccm4 \
        libxcb-image0 \
        libxcb-keysyms1 \
        libxcb-render-util0 \
        libxcb-shape0 \
        libxcb-xinerama0 \
        libxcb-xinput0 \
        libxcb-xfixes0 \
    && locale-gen ja_JP.UTF-8 \
    && rm -f /etc/machine-id /var/lib/dbus/machine-id \
    && dbus-uuidgen --ensure=/etc/machine-id \
    && mkdir -p /var/lib/dbus \
    && ln -sf /etc/machine-id /var/lib/dbus/machine-id \
    && ln -snf /usr/share/zoneinfo/$TZ /etc/localtime \
    && echo $TZ > /etc/timezone \
    && rm -rf /var/lib/apt/lists/*

ENV LANG=ja_JP.UTF-8
ENV LANGUAGE=ja_JP:ja
ENV LC_ALL=ja_JP.UTF-8
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN mkdir -p /app/src /app/results

ENTRYPOINT ["python3", "/app/src/nasa_tlx_tkinter_app.py"]