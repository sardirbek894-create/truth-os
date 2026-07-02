#!/usr/bin/env bash
set -euo pipefail

# Environment variables expected:
# AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, S3_BUCKET, POSTGRES_PASSWORD (or PG password)

DB_HOST="${POSTGRES_HOST:-localhost}"
DB_PORT="${POSTGRES_PORT:-5432}"
DB_USER="${POSTGRES_USER:-olympus}"
DB_NAME="${POSTGRES_DB:-olympus}"
TIMESTAMP=$(date +%Y%m%d%H%M%S)
BACKUP_FILE="${DB_NAME}_${TIMESTAMP}.sql.gz"
S3_PATH="s3://${S3_BUCKET}/database/full/${BACKUP_FILE}"

echo "Starting PostgreSQL backup for ${DB_NAME}..."
export PGPASSWORD="${POSTGRES_PASSWORD}"
pg_dump -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" | gzip > "${BACKUP_FILE}"

echo "Uploading to ${S3_PATH}..."
aws s3 cp "${BACKUP_FILE}" "${S3_PATH}" --sse AES256

echo "Cleaning up old backups (retain 30 days)..."
aws s3 ls "s3://${S3_BUCKET}/database/full/" | while read -r line; do
  createDate=$(echo $line | awk '{print $1" "$2}')
  createDate=$(date -d"$createDate" +%s)
  olderThan=$(date -d"30 days ago" +%s)
  fileName=$(echo $line | awk '{print $4}')
  if [[ $createDate -lt $olderThan ]]; then
    echo "Deleting s3://${S3_BUCKET}/database/full/${fileName}"
    aws s3 rm "s3://${S3_BUCKET}/database/full/${fileName}"
  fi
done

rm "${BACKUP_FILE}"
echo "Backup complete: ${BACKUP_FILE}"
