FROM python:3.9-bullseye
ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Debian 11 is EOL: use the archive mirrors
RUN (sed -i -e 's|deb.debian.org|archive.debian.org|g' \
         -e 's|security.debian.org/debian-security|archive.debian.org/debian-security|g' \
         -e '/bullseye-updates/d' \
         /etc/apt/sources.list /etc/apt/sources.list.d/* 2>/dev/null || true) && \
    echo 'Acquire::Check-Valid-Until "false";' > /etc/apt/apt.conf.d/99archive

RUN apt-get update && apt-get install -y --no-install-recommends \
      build-essential libpq-dev libldap2-dev libsasl2-dev \
      libxml2-dev libxslt1-dev libjpeg-dev zlib1g-dev \
      libfreetype6-dev libssl-dev libffi-dev \
      postgresql-client fonts-dejavu-core ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Old packages need setuptools that still ships pkg_resources,
# including inside pip's isolated build environments
RUN echo 'setuptools<70' > /tmp/constraints.txt
ENV PIP_CONSTRAINT=/tmp/constraints.txt

COPY requirements.txt /tmp/requirements.txt
RUN sed -i '1s/^\xEF\xBB\xBF//' /tmp/requirements.txt && \
    pip install --no-cache-dir -U "pip<24" wheel "setuptools<70" && \
    pip install --no-cache-dir -r /tmp/requirements.txt

WORKDIR /opt/odoo
EXPOSE 8069
