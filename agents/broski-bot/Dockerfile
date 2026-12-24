FROM python:3.11-slim

WORKDIR /app

# Security: non-root user
RUN groupadd -r broski && useradd -r -g broski broski

COPY requirements.txt .
# setuptools and wheel are install tools the bot never uses, and the copies in the base
# image have known HIGH CVEs (CVE-2026-23949, CVE-2026-24049), so remove them.
RUN pip install --no-cache-dir -r requirements.txt \
  && pip uninstall -y setuptools wheel

COPY . .

# Ensure data dirs exist
RUN mkdir -p /opt/hypercode/data/broski-bot/db \
             /opt/hypercode/data/broski-bot/logs \
             /opt/hypercode/data/broski-bot/backups \
  && chown -R broski:broski /app /opt/hypercode

USER broski

# Run the cog bot (Option A — Core-only, no Supabase)
CMD ["python", "-u", "-m", "cogs.bot"]
