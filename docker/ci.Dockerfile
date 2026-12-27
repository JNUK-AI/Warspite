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
        libcxx-devel \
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

RUN python3 -c 'import hashlib, json, pathlib, tarfile, urllib.request; \
    tgz = pathlib.Path("/tmp/typescript-5.8.3.tgz"); \
    urllib.request.urlretrieve("https://registry.npmjs.org/typescript/-/typescript-5.8.3.tgz", tgz); \
    assert hashlib.sha256(tgz.read_bytes()).hexdigest() == "72e75dbeb92c2e6eb9a34cb59d74fab5c2ee6f32a0324a89405f6165d5a08374"; \
    dest = pathlib.Path("/opt/vanguard-tools/typescript/lib"); dest.mkdir(parents=True, exist_ok=True); \
    tf = tarfile.open(tgz, "r:gz"); \
    [dest.joinpath(m.name[12:]).write_bytes(tf.extractfile(m).read()) for m in tf.getmembers() if m.isfile() and m.name.startswith("package/lib/") and not dest.joinpath(m.name[12:]).parent.mkdir(parents=True, exist_ok=True)]; \
    tf.close(); tgz.unlink(); \
    lk = pathlib.Path("/opt/vanguard-tools/toolchain.lock"); d = json.loads(lk.read_text()); \
    dts = "".join(f"{p.name}:{hashlib.sha256(p.read_bytes()).hexdigest()}\n" for p in sorted(dest.glob("lib.*.d.ts"))); \
    d["tools"]["typescript"] = {"module_path": "${VANGUARD_TOOLS_DIR}/typescript/lib/typescript.js", "tsc_path": "${VANGUARD_TOOLS_DIR}/typescript/lib/tsc.js", "lib_dir": "${VANGUARD_TOOLS_DIR}/typescript/lib", "version": "5.8.3", "tarball_sha256": "72e75dbeb92c2e6eb9a34cb59d74fab5c2ee6f32a0324a89405f6165d5a08374", "sha256": hashlib.sha256((dest / "typescript.js").read_bytes()).hexdigest(), "tsc_sha256": hashlib.sha256((dest / "tsc.js").read_bytes()).hexdigest(), "lib_dts_tree_sha256": hashlib.sha256(dts.encode()).hexdigest()}; \
    lk.write_text(json.dumps(d, indent=2) + "\n")'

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
