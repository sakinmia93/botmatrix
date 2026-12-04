# BOT MATRIX — production image for Railway / Docker
FROM node:22-bookworm-slim AS frontend-build
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates python3 \
  && rm -rf /var/lib/apt/lists/*
COPY package.json package-lock.json* ./
RUN npm ci || npm install
COPY index.html vite.config.ts tsconfig.json metadata.json ./
COPY public ./public
COPY src ./src
COPY scripts ./scripts
ENV NODE_ENV=production
# All restore/patch steps are optional — never fail the image build
RUN node scripts/restore_mybots.mjs || true
RUN node scripts/restore_knobs.mjs || true
RUN python3 scripts/patch_settings.py || true
RUN python3 scripts/patch_settings_toggles.py || true
RUN python3 scripts/patch_bot_toggles.py || true
RUN python3 scripts/patch_theme_transition.py || true
RUN python3 scripts/patch_night_mode.py || true
RUN python3 scripts/patch_telegram_theme.py || true
RUN python3 scripts/patch_loaders.py || true
RUN python3 scripts/patch_support_replace_plan.py || true
RUN npx vite build

FROM node:22-bookworm-slim AS production
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python3-pip python3-venv \
    build-essential libffi-dev libssl-dev \
    libjpeg62-turbo libpng16-16 \
    curl ca-certificates \
  && rm -rf /var/lib/apt/lists/*
COPY package.json package-lock.json* ./
RUN (npm ci --omit=dev || npm install --omit=dev) && npm install esbuild --no-save
COPY --from=frontend-build /app/dist ./dist
COPY server.ts tsconfig.json ./
RUN npx esbuild server.ts --bundle --platform=node --format=cjs --packages=external --outfile=dist/server.cjs
COPY backend ./backend
RUN python3 -m pip install --no-cache-dir --break-system-packages -r backend/requirements.txt
RUN mkdir -p /app/storage /app/storage/captcha
ENV NODE_ENV=production \
    API_PORT=5001 \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=8s --start-period=45s --retries=5 \
  CMD curl -fsS "http://127.0.0.1:${PORT:-3000}/health" || exit 1
CMD ["node", "dist/server.cjs"]
