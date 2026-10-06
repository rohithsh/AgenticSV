FROM ubuntu:24.04
RUN apt-get update && apt-get install -y \
    cbmc clang make cmake git python3 && \
    rm -rf /var/lib/apt/lists/*
WORKDIR /work