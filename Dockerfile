FROM python@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76

LABEL org.opencontainers.image.title="AgentShield"
LABEL org.opencontainers.image.description="AI Agent Security Gateway and Runtime Protection"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1 \
    HOME=/home/agentshield \
    PATH=/opt/venv/bin:$PATH

# Keep domain validation offline and temporary caches writable.
ENV TLDEXTRACT_PUBLIC_SUFFIX_LIST_URLS="" \
    XDG_CACHE_HOME=/tmp/agentshield-cache \
    TLDEXTRACT_CACHE=/tmp/agentshield-cache/tldextract

WORKDIR /opt/agentshield

# The non-root UID matches the current local
# development user's UID for future file mounts.

RUN groupadd --gid 1000 agentshield \
    && useradd \
       --uid 1000 \
       --gid 1000 \
       --create-home \
       --shell /usr/sbin/nologin \
       agentshield

# Maintain an isolated Python runtime.

RUN python -m venv /opt/venv

# Remediate the vulnerable pip version in both
# Python environments before installing dependencies.

RUN /usr/local/bin/python -m pip install --no-cache-dir --upgrade "pip==26.3.1" \
    && /opt/venv/bin/python -m pip install --no-cache-dir --upgrade "pip==26.3.1"

COPY requirements.lock.txt /opt/agentshield/requirements.lock.txt

# Install the locked dependencies without
# silently resolving additional packages.

RUN python -m pip install \
        --no-cache-dir \
        --no-deps \
        --only-binary=:all: \
        -r requirements.lock.txt \
    && python -m pip check

# Verify that the required NLP model is available.

RUN python -c "import spacy; spacy.load('en_core_web_sm')"

# Package installation is a build-time responsibility.
# Remove pip and its bundled libraries from the final
# runtime filesystem after dependency validation.

RUN /opt/venv/bin/python -m pip uninstall --yes pip \
    && /usr/local/bin/python -m pip uninstall --yes pip

# Confirm that neither runtime interpreter exposes pip.

RUN /opt/venv/bin/python -c "import importlib.util; raise SystemExit(1 if importlib.util.find_spec('pip') else 0)" \
    && /usr/local/bin/python -c "import importlib.util; raise SystemExit(1 if importlib.util.find_spec('pip') else 0)"


# Copy only application source.

COPY app/ /opt/agentshield/app/

RUN chmod -R a=rX /opt/agentshield/app

USER 1000:1000

EXPOSE 8000

CMD ["uvicorn", "app.gateway:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
