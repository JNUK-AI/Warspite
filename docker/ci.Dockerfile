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
        java-21-openjdk-headless \
        llvm \
        make \
        nodejs \
        python3 \
        python3-coverage \
        python3-pip \
    && dnf clean all \
    && rm -rf /var/cache/dnf/*

COPY --from=syster-builder /opt/syster/bin/syster /usr/local/bin/syster
COPY tools/vanguard/scripts/provision_tools.py /tmp/provision_tools.py

RUN python3 /tmp/provision_tools.py \
        --tools-dir /opt/vanguard-tools \
        --lock-file /opt/vanguard-tools/toolchain.lock \
        --write-lock \
    && rm -f /tmp/provision_tools.py

RUN git config --global --add safe.directory '*'

ENV VANGUARD_TOOLS_DIR=/opt/vanguard-tools \
    CXX=/usr/bin/clang++ \
    ASAN_OPTIONS=detect_leaks=0
