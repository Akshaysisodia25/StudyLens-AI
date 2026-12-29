#!/bin/zsh
set -e
cd "${0:A:h}"
export STUDYLENS_PORT=8011
url=http://127.0.0.1:$STUDYLENS_PORT
unset FAKE_MODELS NIMBUS_ZIP
if [[ -x .venv-drive/bin/python && -n "$DRIVE_FOLDER_ID" && -f "$GOOGLE_APPLICATION_CREDENTIALS" ]]; then
  server=(.venv-drive/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port "$STUDYLENS_PORT")
elif [[ -x .local-drive/Start-Drive.command && -f .local-drive/credentials.json ]]; then
  server=(.local-drive/Start-Drive.command)
else
  echo 'Missing local Drive configuration. See README.md for setup.'
  exit 1
fi
if curl -fsS --max-time 2 "$url/health" 2>/dev/null | grep -q '"dry_run":false'; then
  echo 'StudyLens is already running. If sync is unavailable, stop the existing server before relaunching.'
  open "$url/drive"
  exit 0
fi
echo 'Keep this Terminal window open while using StudyLens. Press Control-C to stop.'
(
  for attempt in {1..30}; do
    if curl -fsS --max-time 1 "$url/health" 2>/dev/null | grep -q '"dry_run":false'; then
      open "$url/drive"
      exit 0
    fi
    sleep 1
  done
) &
exec "${server[@]}"
