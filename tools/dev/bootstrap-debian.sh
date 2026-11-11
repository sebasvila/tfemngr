#!/usr/bin/env bash
#
# Bootstrap the Debian 13 (trixie) host tools used by this repository.
#
# The script intentionally pins the Debian release, Node.js, and uv so a new
# development machine matches the documented baseline. It installs Debian
# packages with apt, then installs Node.js and uv under the current user's
# ~/.local tree. It does not run an apt upgrade or change unrelated packages.
#
# Usage:
#   tools/dev/bootstrap-debian.sh                 # install host tools
#   tools/dev/bootstrap-debian.sh --with-project  # also install project deps
#   tools/dev/bootstrap-debian.sh --check         # report missing tools only
#
# Run as a normal user with sudo access. Do not run this script with sudo.

set -euo pipefail

readonly DEBIAN_CODENAME="trixie"
readonly DEBIAN_VERSION="13"
readonly NODE_VERSION="24.22.1"
readonly NPM_VERSION="11.19.1"
readonly PLAYWRIGHT_VERSION="1.64.1"
readonly NODE_SHA256_X64="6c172a9ab6718f7b801fb5a7bd486af2ee5e32758086a04b84fcce2aa77095e6"
readonly NODE_SHA256_ARM64="dbabf7a1cbf947e6059ffad2c27b80041db97dea1e553b62afdee7f13fca336e"
readonly UV_VERSION="0.13.5"
readonly UV_INSTALLER_SHA256="1c6e7f025499664633ac2dce43a210800510e9ef0625c52e034a8afdf8bf177a"

readonly NODE_HOME="$HOME/.local/share/node"
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd -- "$SCRIPT_DIR/../.." && pwd)"

APT_PACKAGES=(
  build-essential
  ca-certificates
  chromium
  curl
  docker-buildx
  docker-compose
  docker.io
  fonts-liberation
  git
  make
  openssh-client
  pandoc
  python3
  python3-dev
  python3-pypdf
  python3-venv
  xz-utils
)

WITH_PROJECT=0
CHECK_ONLY=0
NEED_RELOGIN=0
TMP_DIR=""
MISSING=()

usage() {
  cat <<'EOF'
Usage: tools/dev/bootstrap-debian.sh [OPTIONS]

Supported host: Debian 13 (trixie), amd64 or arm64.

Options:
  --check         Check the host without changing it. Exit non-zero if a
                  package, command, version, or Docker group is missing.
  --with-project  After installing host tools, run:
                    make install
                    make frontend-install
                    make visual-install
  -h, --help      Show this help.

The script installs Debian packages with apt, then installs Node.js 24.22.1
and uv 0.13.5 under ~/.local. It does not run apt upgrade.
EOF
}

log() {
  printf '==> %s\n' "$*"
}

warn() {
  printf 'warning: %s\n' "$*" >&2
}

fail() {
  printf 'error: %s\n' "$*" >&2
  exit 1
}

cleanup() {
  if [ -n "${TMP_DIR:-}" ]; then
    rm -rf -- "$TMP_DIR"
  fi
}
trap cleanup EXIT

parse_args() {
  while [ "$#" -gt 0 ]; do
    case "$1" in
      --check)
        CHECK_ONLY=1
        ;;
      --with-project)
        WITH_PROJECT=1
        ;;
      -h|--help)
        usage
        exit 0
        ;;
      *)
        usage >&2
        fail "unknown option: $1"
        ;;
    esac
    shift
  done

  if [ "$CHECK_ONLY" -eq 1 ] && [ "$WITH_PROJECT" -eq 1 ]; then
    fail "--check and --with-project cannot be combined"
  fi
}

check_debian_release() {
  [ -r /etc/os-release ] || fail "/etc/os-release is missing; Debian 13 is required"
  # shellcheck disable=SC1091
  . /etc/os-release

  if [ "${ID:-}" != "debian" ] ||
    [ "${VERSION_ID:-}" != "$DEBIAN_VERSION" ] ||
    [ "${VERSION_CODENAME:-}" != "$DEBIAN_CODENAME" ]; then
    fail "unsupported host: need Debian $DEBIAN_VERSION ($DEBIAN_CODENAME), found ${PRETTY_NAME:-unknown}"
  fi
}

prepend_local_bin() {
  [ -d "$HOME/.local/bin" ] || return 0

  case ":$PATH:" in
    "$HOME/.local/bin:"*) ;;
    *) export PATH="$HOME/.local/bin:$PATH" ;;
  esac
}

append_local_bin_block() {
  local profile="$1"

  if ! grep -Fq '# tfemngr: local tools' "$profile" 2>/dev/null; then
    cat >>"$profile" <<'EOF'

# tfemngr: local tools
case ":$PATH:" in
  "$HOME/.local/bin:"*) ;;
  *) export PATH="$HOME/.local/bin:$PATH" ;;
esac
EOF
    log "Added ~/.local/bin to $profile."
  fi
}

ensure_local_bin_profile() {
  append_local_bin_block "$HOME/.profile"
  append_local_bin_block "$HOME/.bashrc"
}

make_tmp() {
  if [ -z "$TMP_DIR" ]; then
    TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/tfemngr-bootstrap.XXXXXX")"
  fi
}

download() {
  local url="$1"
  local output="$2"

  curl \
    --fail \
    --silent \
    --show-error \
    --location \
    --connect-timeout 15 \
    --retry 3 \
    --retry-delay 2 \
    --proto '=https' \
    --tlsv1.2 \
    --output "$output" \
    "$url"
}

verify_sha256() {
  local expected="$1"
  local file="$2"

  if ! printf '%s  %s\n' "$expected" "$file" | sha256sum -c - >/dev/null 2>&1; then
    fail "SHA-256 verification failed for $(basename -- "$file")"
  fi
}

install_node() {
  local arch
  local sha256
  local name
  local dest
  local archive

  case "$(uname -m)" in
    x86_64)
      arch="x64"
      sha256="$NODE_SHA256_X64"
      ;;
    aarch64)
      arch="arm64"
      sha256="$NODE_SHA256_ARM64"
      ;;
    *)
      fail "unsupported CPU architecture: $(uname -m); Node.js bootstrap supports amd64 and arm64"
      ;;
  esac

  name="node-v${NODE_VERSION}-linux-${arch}"
  dest="$NODE_HOME/$name"

  if [ ! -x "$dest/bin/node" ]; then
    make_tmp
    archive="$TMP_DIR/$name.tar.xz"

    log "Downloading Node.js $NODE_VERSION for linux-$arch..."
    download "https://nodejs.org/dist/v${NODE_VERSION}/${name}.tar.xz" "$archive"
    verify_sha256 "$sha256" "$archive"

    if [ -e "$dest" ]; then
      rm -rf -- "$dest"
    fi

    log "Installing Node.js under $NODE_HOME..."
    mkdir -p "$NODE_HOME"
    tar -xJf "$archive" -C "$TMP_DIR"
    mv -- "$TMP_DIR/$name" "$NODE_HOME/"
  fi

  ln -sfn "$dest" "$NODE_HOME/current"
  ln -sfn "$NODE_HOME/current/bin/node" "$HOME/.local/bin/node"
  ln -sfn "$NODE_HOME/current/bin/npm" "$HOME/.local/bin/npm"
  ln -sfn "$NODE_HOME/current/bin/npx" "$HOME/.local/bin/npx"
  if [ -e "$NODE_HOME/current/bin/corepack" ]; then
    ln -sfn "$NODE_HOME/current/bin/corepack" "$HOME/.local/bin/corepack"
  fi
}

install_uv() {
  local installed_version
  local installer

  installed_version="$("$HOME/.local/bin/uv" --version 2>/dev/null || true)"
  case "$installed_version" in
    "uv $UV_VERSION"*) return ;;
  esac

  make_tmp
  installer="$TMP_DIR/uv-install.sh"

  log "Installing uv $UV_VERSION under $HOME/.local/bin..."
  download "https://astral.sh/uv/$UV_VERSION/install.sh" "$installer"
  verify_sha256 "$UV_INSTALLER_SHA256" "$installer"
  env UV_NO_MODIFY_PATH=1 UV_UNMANAGED_INSTALL="$HOME/.local/bin" sh "$installer"
}

install_playwright() {
  local installed_version

  installed_version="$(
    NODE_PATH="$(npm root -g)" node -e \
      'process.stdout.write(require("playwright/package.json").version)' 2>/dev/null || true
  )"
  if [ "$installed_version" = "$PLAYWRIGHT_VERSION" ]; then
    return
  fi

  log "Installing Playwright $PLAYWRIGHT_VERSION globally..."
  PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 \
    npm install --global --no-audit --no-fund "playwright@$PLAYWRIGHT_VERSION"
}

install_frontend_playwright() {
  if [ ! -d "$ROOT_DIR/frontend/node_modules/@playwright/test" ]; then
    warn "frontend Playwright is not installed; run make frontend-install first."
    return
  fi

  log "Installing Playwright Chromium for frontend visual checks..."
  (cd "$ROOT_DIR/frontend" && npx playwright install chromium)
}

configure_docker() {
  if command -v systemctl >/dev/null 2>&1 && [ -d /run/systemd/system ]; then
    sudo systemctl enable --now docker ||
      warn "could not start docker.service; start Docker manually before running Compose"
  else
    warn "systemd is not running; start Docker manually before running Compose"
  fi

  if ! id -nG "$(id -un)" | tr ' ' '\n' | grep -qx docker; then
    sudo usermod -aG docker "$(id -un)"
    NEED_RELOGIN=1
    warn "added $(id -un) to the docker group; log out and back in (or run 'newgrp docker')"
  fi
}

check_package() {
  local package="$1"
  local status

  status="$(dpkg-query -W -f='${db:Status-Status}' "$package" 2>/dev/null || true)"
  if [ "$status" != "installed" ]; then
    MISSING+=("package: $package")
  fi
}

check_command() {
  local command_name="$1"

  if ! command -v "$command_name" >/dev/null 2>&1; then
    MISSING+=("command: $command_name")
  fi
}

check_python() {
  if ! python3 -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)' 2>/dev/null; then
    MISSING+=("command: python3 >= 3.12")
  fi

  if ! python3 -c 'import ensurepip, venv' 2>/dev/null; then
    MISSING+=("python: venv/ensurepip support")
  fi
}

check_node() {
  local version

  if ! command -v node >/dev/null 2>&1; then
    MISSING+=("command: node v$NODE_VERSION")
    return
  fi

  version="$(node --version 2>/dev/null || true)"
  if [ "$version" != "v$NODE_VERSION" ]; then
    MISSING+=("version: node v$NODE_VERSION (found ${version:-none})")
  fi
}

check_npm() {
  local version

  if ! command -v npm >/dev/null 2>&1; then
    MISSING+=("command: npm $NPM_VERSION")
    return
  fi

  version="$(npm --version 2>/dev/null || true)"
  if [ "$version" != "$NPM_VERSION" ]; then
    MISSING+=("version: npm $NPM_VERSION (found ${version:-none})")
  fi
}

check_uv() {
  local version

  if ! command -v uv >/dev/null 2>&1; then
    MISSING+=("command: uv $UV_VERSION")
    return
  fi

  version="$(uv --version 2>/dev/null || true)"
  case "$version" in
    "uv $UV_VERSION"*) ;;
    *) MISSING+=("version: uv $UV_VERSION (found ${version:-none})") ;;
  esac
}

check_architecture_tools() {
  if ! python3 -c 'import pypdf' >/dev/null 2>&1; then
    MISSING+=("python module: pypdf")
  fi

  if ! NODE_PATH="$(npm root -g 2>/dev/null || true):/usr/share/nodejs" \
    node -e 'require("playwright")' >/dev/null 2>&1; then
    MISSING+=("npm package: playwright $PLAYWRIGHT_VERSION")
  fi
}

check_compose() {
  if ! command -v docker >/dev/null 2>&1; then
    MISSING+=("command: docker")
    return
  fi

  if ! docker compose version >/dev/null 2>&1; then
    MISSING+=("docker compose plugin")
  fi
}

check_docker_group() {
  if ! id -nG "$(id -un)" | tr ' ' '\n' | grep -qx docker; then
    MISSING+=("docker group membership (log out/in after adding it)")
  fi
}

verify_host() {
  local mode="${1:-install}"
  local package
  local command_name

  log "Checking host tools..."
  MISSING=()

  for package in "${APT_PACKAGES[@]}"; do
    check_package "$package"
  done

  for command_name in apt-get dpkg-query git make curl python3 pandoc chromium docker sudo sha256sum tar xz; do
    check_command "$command_name"
  done

  check_python
  check_node
  check_npm
  check_uv
  check_architecture_tools
  check_compose

  if [ "$mode" = "check" ]; then
    check_docker_group
  fi

  if [ "${#MISSING[@]}" -gt 0 ]; then
    printf 'Missing host requirements:\n' >&2
    printf '  - %s\n' "${MISSING[@]}" >&2
    return 1
  fi

  if [ "$mode" = "install" ] && [ "$NEED_RELOGIN" -eq 1 ]; then
    warn "Docker works after the group change is applied to a new login shell."
  fi

  log "Host tools are ready."
}

install_host_packages() {
  command -v sudo >/dev/null 2>&1 || fail "sudo is required to install Debian packages"
  command -v apt-get >/dev/null 2>&1 || fail "apt-get is required; this script supports Debian 13 only"

  log "Updating Debian package metadata..."
  sudo env DEBIAN_FRONTEND=noninteractive apt-get update

  log "Installing Debian development packages..."
  sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y "${APT_PACKAGES[@]}"
}

main() {
  parse_args "$@"
  check_debian_release

  if [ "$(id -u)" -eq 0 ]; then
    fail "run this script as a normal user, not root; it uses sudo for system packages"
  fi

  if [ "$CHECK_ONLY" -eq 0 ]; then
    mkdir -p "$HOME/.local/bin"
  fi
  prepend_local_bin

  if [ "$CHECK_ONLY" -eq 1 ]; then
    verify_host check
    return
  fi

  ensure_local_bin_profile
  install_host_packages
  configure_docker
  install_node
  install_uv
  install_playwright
  verify_host install

  if [ "$WITH_PROJECT" -eq 1 ]; then
    log "Installing Python and frontend project dependencies..."
    make -C "$ROOT_DIR" install
    make -C "$ROOT_DIR" frontend-install
    install_frontend_playwright
  fi

  cat <<'EOF'

Bootstrap complete.

Next steps:
  make install                 # if you did not use --with-project
  make frontend-install        # if you did not use --with-project
  make visual-install          # if you did not use --with-project
  make migrate
  make seed
  make bootstrap EMAIL=admin@example.com NAME='System administrator'
  make backend-run
  make frontend-dev
EOF

  if [ "$NEED_RELOGIN" -eq 1 ]; then
    warn "Log out and back in, or run 'newgrp docker', before using Docker."
  fi
}

main "$@"
