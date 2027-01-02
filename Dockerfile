# Dockerfile for mint:latest
FROM alpine:3.21 AS prep
RUN mkdir -p /rootfs/tmp && chmod 1777 /rootfs/tmp

FROM scratch
ARG TARGETARCH
LABEL org.opencontainers.image.source="https://github.com/saikiranp-24/mint"
COPY --from=prep /rootfs /
COPY --chmod=0755 ${TARGETARCH}/mint /mint
WORKDIR /work
ENTRYPOINT ["/mint"]
