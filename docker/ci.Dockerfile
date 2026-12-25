# Pinned Fedora 44 toolchain image matching Warspite's local verification environment.
# Build from the repository root (with tools/vanguard submodule initialised):
#   docker build -f docker/ci.Dockerfile -t ghcr.io/jnuk-ai/warspite-ci:latest .

FROM fedora:44 AS syster-builder

RUN dnf install -y --setopt=install_weak_deps=False \
        cargo \
        gcc \
        rust \
    && dnf clean all \
    && rm -rf /var/cache/dnf/*

RUN cargo install --locked syster-cli --version 0.5.1-alpha --root /opt/syster

FROM fedora:44

RUN dnf install -y --setopt=install_weak_deps=False \
        binutils \
        ccache \
        clang \
        clang-libs \
        clang-tools-extra \
        cmake \
        compiler-rt \
        doxygen \
        gcc \
        gcc-c++ \
        git \
        java-25-openjdk-headless \
        llvm \
        make \
        nodejs22 \
        nodejs22-bin \
        python3 \
        python3-pip \
    && dnf clean all \
    && rm -rf /var/cache/dnf/*

RUN python3 -m pip install --no-cache-dir coverage

COPY --from=syster-builder /opt/syster/bin/syster /usr/local/bin/syster
COPY tools/vanguard/scripts/provision_tools.py /tmp/provision_tools.py

RUN python3 /tmp/provision_tools.py \
        --tools-dir /opt/vanguard-tools \
        --lock-file /opt/vanguard-tools/toolchain.lock \
        --write-lock \
    && rm -f /tmp/provision_tools.py

RUN git config --global --add safe.directory '*'

RUN for tool in clang++ clang-format g++ gcov cmake doxygen node nm java syster; do \
        command -v "$tool" > /dev/null; \
    done \
    && python3 -m coverage --version

LABEL org.opencontainers.image.source="https://github.com/JNUK-AI/Warspite" \
      org.opencontainers.image.description="Warspite CI verification toolchain (Fedora 44, Clang C++23, syster, Z3, TLC)"

ENV VANGUARD_TOOLS_DIR=/opt/vanguard-tools \
    CXX=/usr/bin/clang++ \
    ASAN_OPTIONS=detect_leaks=0
