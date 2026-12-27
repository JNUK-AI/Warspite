# Offline rootless Podman verification image for Warspite.
# Derived from the locally pinned Vanguard full image (no consumer repository inside the image).
FROM localhost/vanguard-full@sha256:cfdda24389296ca634a8735d16cd9f4b6927ab577be3e01a26419844e78eec22

LABEL org.opencontainers.image.title="warspite-verify" \
      org.opencontainers.image.description="Offline Warspite formal verification and quality-gate runtime (Podman)" \
      org.opencontainers.image.source="https://github.com/JNUK-AI/Warspite"

USER 0

ARG SYSTER_SHA256="8c38a1ee63466dacdef4ed36bad4c21da5c3b8415e8f072f9497d94c5bcb3ab5"
ARG Z3_LIB_SHA256="89456c35d2deb579a6a73f012d366148baa54d750f547069b89d86ee616d89cb"
ARG TLC_JAR_SHA256="936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88"
ARG TYPESCRIPT_JS_SHA256="dd17428736a07e1db1a138d8a14295ddb2699ba780ee15038acdd2c6da5373a0"
ARG TSC_JS_SHA256="2cffde0b8c6760dfb0b5b0382bbb7e00ba6a8b2d981b9205b256a700a481d983"

RUN dnf -y install --setopt=install_weak_deps=False \
        nodejs22 nodejs22-bin binutils make llvm libcxx-devel && \
    dnf clean all && \
    python3 -m pip install --no-cache-dir coverage

COPY tools/syster /opt/vanguard-tools/bin/syster
COPY tools/typescript/lib /opt/vanguard-tools/typescript/lib

RUN chmod +x /opt/vanguard-tools/bin/syster && \
    echo "${SYSTER_SHA256}  /opt/vanguard-tools/bin/syster" | sha256sum -c - && \
    echo "${Z3_LIB_SHA256}  /opt/vanguard-tools/z3-venv/lib/python3.14/site-packages/z3/lib/libz3.so" | sha256sum -c - && \
    echo "${TLC_JAR_SHA256}  /opt/vanguard-tools/tlc/tla2tools.jar" | sha256sum -c - && \
    echo "${TYPESCRIPT_JS_SHA256}  /opt/vanguard-tools/typescript/lib/typescript.js" | sha256sum -c - && \
    echo "${TSC_JS_SHA256}  /opt/vanguard-tools/typescript/lib/tsc.js" | sha256sum -c - && \
    node --version && \
    python3 -m coverage --version && \
    chown -R 65532:65532 /opt/vanguard-tools /work /out /tmp/vanguard

ENV CXX=/usr/bin/clang++ \
    ASAN_OPTIONS=detect_leaks=0

USER 65532:65532
WORKDIR /work
ENTRYPOINT ["python3"]
