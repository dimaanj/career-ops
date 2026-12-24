#!/usr/bin/env bash
set -euo pipefail

# ADR: docs/adr/0012-007-career-ops-kz-setup-safety.md
# Idempotent, offline installer for the local career-ops-kz package.
# All source/target validation happens before any write to the target root.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
SOURCE_PACKAGE="${REPO_ROOT}/career-ops-kz"
TEMPLATES_DIR="${SOURCE_PACKAGE}/templates"
PARSERS_DIR="${SOURCE_PACKAGE}/local/kz"
DEFAULT_CAREER_OPS_ROOT="${REPO_ROOT}/career-ops"

# ADR: docs/adr/0012-007-career-ops-kz-setup-safety.md
MARKER_START="# >>> career-ops-kz"
MARKER_END="# <<< career-ops-kz"
EXPECTED_TEMPLATES=(cv.md profile.yml _profile.md portals.kz.snippet.yml)
EXPECTED_PARSERS=(kz_jobs.py kz_http.py hh-kz-jobs.py astana-hub-jobs.py workbench-kz-jobs.py telegram-kz-feed.py)

FORCE=0
CAREER_OPS_ROOT=""
TMP_DIR=""

cleanup() {
  if [ -n "${TMP_DIR}" ] && [ -d "${TMP_DIR}" ]; then
    rm -rf -- "${TMP_DIR}"
  fi
}
trap cleanup EXIT

fail() {
  printf 'error: %s\n' "$*" >&2
  exit 1
}

usage() {
  printf 'Usage: %s [--career-ops-root PATH] [--force]\n' "$(basename "$0")"
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --career-ops-root)
      if [ "$#" -lt 2 ] || [ -z "${2:-}" ] || [[ "${2:-}" == --* ]]; then
        fail "--career-ops-root requires a path"
      fi
      CAREER_OPS_ROOT="$2"
      shift 2
      ;;
    --career-ops-root=*)
      CAREER_OPS_ROOT="${1#*=}"
      if [ -z "${CAREER_OPS_ROOT}" ]; then
        fail "--career-ops-root requires a path"
      fi
      shift
      ;;
    --force)
      FORCE=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      fail "unknown option: $1"
      ;;
  esac
done

if [ -z "${CAREER_OPS_ROOT}" ]; then
  CAREER_OPS_ROOT="${DEFAULT_CAREER_OPS_ROOT}"
fi

if [ ! -e "${CAREER_OPS_ROOT}" ]; then
  fail "career-ops root does not exist: ${CAREER_OPS_ROOT}"
fi
if [ ! -d "${CAREER_OPS_ROOT}" ]; then
  fail "career-ops root is not a directory: ${CAREER_OPS_ROOT}"
fi
CAREER_OPS_ROOT="$(cd "${CAREER_OPS_ROOT}" && pwd)"

# ADR: docs/adr/0012-007-career-ops-kz-setup-safety.md
validate_source_manifest() {
  local template_file parser_file
  for template_file in "${EXPECTED_TEMPLATES[@]}"; do
    if [ ! -f "${TEMPLATES_DIR}/${template_file}" ]; then
      fail "missing template: ${TEMPLATES_DIR}/${template_file}"
    fi
  done
  if [ ! -d "${PARSERS_DIR}" ]; then
    fail "missing local parser directory: ${PARSERS_DIR}"
  fi
  for parser_file in "${EXPECTED_PARSERS[@]}"; do
    if [ ! -f "${PARSERS_DIR}/${parser_file}" ]; then
      fail "missing local parser source: ${PARSERS_DIR}/${parser_file}"
    fi
  done
}

# ADR: docs/adr/0012-007-career-ops-kz-setup-safety.md
ensure_tmp_dir() {
  if [ -z "${TMP_DIR}" ]; then
    TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/career-ops-kz.XXXXXX")"
  fi
}

# ADR: docs/adr/0012-007-career-ops-kz-setup-safety.md
validate_marker_sequence() {
  local file="$1"
  local label="$2"
  if ! awk -v start="${MARKER_START}" -v end="${MARKER_END}" '
    BEGIN { in_block = 0; bad = 0 }
    $0 == start {
      if (in_block) {
        bad = 1
        exit 1
      }
      in_block = 1
      next
    }
    $0 == end {
      if (!in_block) {
        bad = 1
        exit 1
      }
      in_block = 0
      next
    }
    END {
      if (in_block) {
        bad = 1
      }
      exit bad ? 1 : 0
    }
  ' "${file}"; then
    fail "malformed career-ops-kz markers in ${label}"
  fi
}

# ADR: docs/adr/0012-007-career-ops-kz-setup-safety.md
extract_marker_block() {
  local snippet="$1"
  local output="$2"
  local starts ends
  starts="$(grep -cFx -- "${MARKER_START}" "${snippet}" || true)"
  ends="$(grep -cFx -- "${MARKER_END}" "${snippet}" || true)"
  if [ "${starts}" -ne 1 ] || [ "${ends}" -ne 1 ]; then
    fail "portals snippet must contain exactly one marker block"
  fi
  validate_marker_sequence "${snippet}" "portals snippet"
  awk -v start="${MARKER_START}" -v end="${MARKER_END}" '
    $0 == start { in_block = 1 }
    in_block { print }
    $0 == end { in_block = 0 }
  ' "${snippet}" > "${output}"
  if ! grep -qFx -- "${MARKER_START}" "${output}" || ! grep -qFx -- "${MARKER_END}" "${output}"; then
    fail "could not extract marker block from portals snippet"
  fi
}

# ADR: docs/adr/0012-007-career-ops-kz-setup-safety.md
validate_target_layout() {
  local root="$1"
  local relative path parser_file
  for relative in "config" "modes" "local" "local/kz"; do
    path="${root}/${relative}"
    if [ -e "${path}" ] && [ ! -d "${path}" ]; then
      fail "refusing to replace non-directory path: ${path}"
    fi
  done
  for relative in "cv.md" "config/profile.yml" "modes/_profile.md" "portals.yml"; do
    path="${root}/${relative}"
    if [ -e "${path}" ] && [ ! -f "${path}" ]; then
      fail "refusing to overwrite non-regular file: ${path}"
    fi
  done
  for parser_file in "${EXPECTED_PARSERS[@]}"; do
    path="${root}/local/kz/${parser_file}"
    if [ -e "${path}" ] && [ ! -f "${path}" ]; then
      fail "refusing to overwrite non-regular file: ${path}"
    fi
  done
}

# ADR: docs/adr/0012-007-career-ops-kz-setup-safety.md
stage_portals_update() {
  local target="$1"
  local snippet="$2"
  local block_file="$3"
  local staged="$4"
  if [ ! -e "${target}" ]; then
    cp -f -- "${snippet}" "${staged}"
    return 0
  fi
  if [ ! -f "${target}" ]; then
    fail "refusing to overwrite non-regular portals.yml: ${target}"
  fi
  validate_marker_sequence "${target}" "${target}"
  local target_starts
  target_starts="$(grep -cFx -- "${MARKER_START}" "${target}" || true)"
  if [ "${target_starts}" -ge 1 ]; then
    awk -v start="${MARKER_START}" -v end="${MARKER_END}" -v block_file="${block_file}" '
      BEGIN { inserted = 0; skipping = 0 }
      $0 == start {
        if (!inserted) {
          while ((getline line < block_file) > 0) {
            print line
          }
          close(block_file)
          inserted = 1
        }
        skipping = 1
        next
      }
      $0 == end {
        if (skipping) {
          skipping = 0
          next
        }
      }
      skipping { next }
      { print }
    ' "${target}" > "${staged}"
    return 0
  fi

  local tracked_line_number tracked_count tracked_line
  tracked_count="$(grep -c '^tracked_companies:' "${target}" || true)"
  if [ "${tracked_count}" -gt 1 ]; then
    fail "portals.yml has multiple tracked_companies sections; merge them manually"
  fi
  tracked_line_number="$(grep -n '^tracked_companies:' "${target}" | head -n 1 | cut -d: -f1 || true)"
  if [ -n "${tracked_line_number}" ]; then
    tracked_line="$(sed -n "${tracked_line_number}p" "${target}")"
    if [[ "${tracked_line}" =~ ^tracked_companies:[[:space:]]*$ ]] || [[ "${tracked_line}" =~ ^tracked_companies:[[:space:]]+#.*$ ]]; then
      awk -v target_line="${tracked_line_number}" -v block_file="${block_file}" '
        NR == target_line {
          print
          while ((getline line < block_file) > 0) {
            print line
          }
          close(block_file)
          next
        }
        { print }
      ' "${target}" > "${staged}"
    elif [[ "${tracked_line}" =~ ^tracked_companies:[[:space:]]*\[[[:space:]]*\][[:space:]]*(#.*)?$ ]]; then
      awk -v target_line="${tracked_line_number}" -v block_file="${block_file}" '
        NR == target_line {
          print "tracked_companies:"
          while ((getline line < block_file) > 0) {
            print line
          }
          close(block_file)
          next
        }
        { print }
      ' "${target}" > "${staged}"
    else
      fail "portals.yml uses an unsupported inline tracked_companies list; convert it to a block list first"
    fi
    return 0
  fi

  if [ -s "${target}" ] && [ -n "$(tail -c 1 -- "${target}")" ]; then
    cp -f -- "${target}" "${staged}"
    printf '\n' >> "${staged}"
  else
    cp -f -- "${target}" "${staged}"
  fi
  {
    printf 'tracked_companies:\n'
    cat -- "${block_file}"
  } >> "${staged}"
}

# ADR: docs/adr/0012-007-career-ops-kz-setup-safety.md
# ADR: docs/adr/0010-007-career-ops-kz-templates-and-setup.md
install_user_file() {
  local template="$1"
  local destination="$2"
  if [ -e "${destination}" ]; then
    if [ ! -f "${destination}" ]; then
      fail "refusing to overwrite non-regular file: ${destination}"
    fi
    if [ "${FORCE}" -ne 1 ]; then
      return 0
    fi
  fi
  cp -f -- "${template}" "${destination}"
}

validate_source_manifest
validate_target_layout "${CAREER_OPS_ROOT}"
ensure_tmp_dir
MARKER_BLOCK_FILE="${TMP_DIR}/block.yml"
STAGED_PORTALS_FILE="${TMP_DIR}/portals.yml"
extract_marker_block "${TEMPLATES_DIR}/portals.kz.snippet.yml" "${MARKER_BLOCK_FILE}"
stage_portals_update \
  "${CAREER_OPS_ROOT}/portals.yml" \
  "${TEMPLATES_DIR}/portals.kz.snippet.yml" \
  "${MARKER_BLOCK_FILE}" \
  "${STAGED_PORTALS_FILE}"

mkdir -p "${CAREER_OPS_ROOT}/config" "${CAREER_OPS_ROOT}/modes" "${CAREER_OPS_ROOT}/local/kz"

install_user_file "${TEMPLATES_DIR}/cv.md" "${CAREER_OPS_ROOT}/cv.md"
install_user_file "${TEMPLATES_DIR}/profile.yml" "${CAREER_OPS_ROOT}/config/profile.yml"
install_user_file "${TEMPLATES_DIR}/_profile.md" "${CAREER_OPS_ROOT}/modes/_profile.md"

for parser_file in "${EXPECTED_PARSERS[@]}"; do
  destination_parser="${CAREER_OPS_ROOT}/local/kz/${parser_file}"
  cp -f -- "${PARSERS_DIR}/${parser_file}" "${destination_parser}"
  chmod +x "${destination_parser}"
done

PORTALS_TARGET="${CAREER_OPS_ROOT}/portals.yml"
if [ -e "${PORTALS_TARGET}" ]; then
  cat -- "${STAGED_PORTALS_FILE}" > "${PORTALS_TARGET}"
else
  cp -f -- "${STAGED_PORTALS_FILE}" "${PORTALS_TARGET}"
fi

printf 'Setup complete: %s\n' "${CAREER_OPS_ROOT}"
