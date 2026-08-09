# Pinned to Ubuntu 24.04, matching the supported host contract.
FROM ubuntu:24.04@sha256:561618e2c15bf2397621dd04f96926663a3b5616c189cf7e38db7e82f5c538ea

ARG RUNNER_VERSION=2.328.0
ARG RUNNER_SHA256=01066fad3a2893e63e6ca880ae3a1fad5bf9329d60e77ee15f2b97c148c3cd4e

ENV DEBIAN_FRONTEND=noninteractive \
    RUNNER_ALLOW_RUNASROOT=false \
    RUNNER_HOME=/opt/actions-runner

RUN apt-get update \
    && apt-get install --no-install-recommends -y \
       ca-certificates curl git jq libicu74 libssl3 libkrb5-3 zlib1g \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --home-dir /home/runner --uid 1001 runner \
    && mkdir -p /opt/actions-runner /runner-state \
    && curl --fail --location --output /tmp/actions-runner.tar.gz \
       "https://github.com/actions/runner/releases/download/v${RUNNER_VERSION}/actions-runner-linux-x64-${RUNNER_VERSION}.tar.gz" \
    && echo "${RUNNER_SHA256}  /tmp/actions-runner.tar.gz" | sha256sum --check \
    && tar --extract --file /tmp/actions-runner.tar.gz --directory /opt/actions-runner \
    && rm /tmp/actions-runner.tar.gz \
    && chown --recursive runner:runner /opt/actions-runner /runner-state

COPY --chmod=0755 entrypoint.sh /usr/local/bin/runner-entrypoint

USER runner
WORKDIR /runner-state
ENTRYPOINT ["/usr/local/bin/runner-entrypoint"]
