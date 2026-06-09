# ── Stage 1: builder ──────────────────────────────────────────────────────────
FROM rust:1.83 AS builder

WORKDIR /app

# Cache de dependencias: compila un binario vacío primero
COPY Cargo.toml Cargo.lock ./
RUN mkdir src && echo "fn main() {}" > src/main.rs \
    && cargo build --release \
    && rm -rf src

# Compilación real
COPY src ./src
RUN touch src/main.rs && cargo build --release

# ── Stage 2: runtime ──────────────────────────────────────────────────────────
FROM debian:bookworm-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /app/target/release/api_worker /usr/local/bin/api_worker

EXPOSE 9200

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:9200/health || exit 1

CMD ["api_worker"]
