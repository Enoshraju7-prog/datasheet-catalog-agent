#!/usr/bin/env bash
# Build the docs-theme site (the submission look) and deploy it to its own Vercel project.
# The study-theme site (datasheet-catalog-agent.vercel.app) is separate and rebuilds from git on every push.
#
#   bash site/deploy-docs.sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
PROJECT="datasheet-catalog-demo-pack"
URL="https://${PROJECT}.vercel.app"

cd "$HERE"
SITE_THEME=docs SITE_URL="$URL" node build.mjs

# Deploy from a folder named after the project; the Vercel link is kept in site/.vercel-docs/ (git-ignored).
STAGE="$(mktemp -d)/$PROJECT"
mkdir -p "$STAGE"
cp -R _out_docs/. "$STAGE/"
if [ -d .vercel-docs ]; then cp -R .vercel-docs "$STAGE/.vercel"; fi
(cd "$STAGE" && vercel deploy --prod --yes)
mkdir -p .vercel-docs && cp "$STAGE/.vercel/project.json" .vercel-docs/project.json
echo "Live: $URL"
