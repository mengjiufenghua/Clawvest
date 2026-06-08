# OpenClaw Docker sandbox for xiaotouxia
# Isolated environment: read-only skills, limited network, no host access

FROM node:22-bookworm-slim

# Create non-root user
RUN useradd --create-home --shell /bin/bash openclawuser

# Install OpenClaw globally
RUN npm install -g openclaw@2026.5.28

# Create config directory
RUN mkdir -p /home/openclawuser/.openclaw && chown -R openclawuser:openclawuser /home/openclawuser

# Copy config
COPY --chown=openclawuser:openclawuser openclaw.json /home/openclawuser/.openclaw/openclaw.json
COPY --chown=openclawuser:openclawuser openclaw.env /home/openclawuser/.openclaw/.env

# Skills directory (read-only, mounted at runtime)
RUN mkdir -p /skills && chown -R openclawuser:openclawuser /skills

USER openclawuser
WORKDIR /home/openclawuser

EXPOSE 18789

# Run Gateway with HTTP API
CMD ["openclaw", "gateway", "--port", "18789", "--host", "0.0.0.0"]
