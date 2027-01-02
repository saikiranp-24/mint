#!/bin/sh
set -eu

# Set repo and install directories
REPO="saikiranp-24/mint"
INSTALL_DIR="${HOME}/.local/bin"

# Check Operating System
if [ "$(uname -s)" != "Linux" ]; then
    echo "Error: This script is for Linux only."
    echo "macOS: brew install saikiranp-24/tap/mint"
    echo "Windows: scoop install mint"
    exit 1
fi

# Check whether `curl` exists
if command -v curl >/dev/null 2>&1; then
    FETCH_CMD="curl -fsSL"
    HEADER_CMD="curl -fsSI"
# Check whether `wget` exists
elif command -v wget >/dev/null 2>&1; then
    FETCH_CMD="wget -qO-"
    HEADER_CMD="wget -S --spider"
else
    # If both `curl` and `wget` are unavailable
    echo "Error: curl or wget is required."
    exit 1
fi

# Fetch architecture
ARCH=$(uname -m)
case "$ARCH" in
    x86_64|amd64) TARGET_ARCH="x86_64" ;;
    aarch64|arm64) TARGET_ARCH="aarch64" ;;
    *) echo "Unsupported architecture: $ARCH"; exit 1 ;;
esac

# Check `libc`
LIBC="gnu"
if [ -f /lib/ld-musl-${TARGET_ARCH}.so.1 ] || command -v apk >/dev/null 2>&1; then
    LIBC="musl"
else
    # Fallback to checking ldd safely without using --version
    if ldd /bin/sh 2>&1 | grep -q 'musl'; then
        LIBC="musl"
    fi
fi

# Set download target based on `arch` and `libc`
TARGET="${TARGET_ARCH}-unknown-linux-${LIBC}"

# Fetch latest version from GitHub
echo "Fetching latest version..."
VERSION=$($HEADER_CMD "https://github.com/$REPO/releases/latest" 2>&1 | grep -i "^[[:space:]]*location:" | grep -Eo "v[0-9]+\.[0-9]+\.[0-9]+" | head -n 1 || true)

if [ -z "$VERSION" ]; then
    echo "Error: Failed to fetch latest version."
    exit 1
fi

# Set `filename`, `download url`, and `checksum url`
FILENAME="mint-${VERSION}-${TARGET}.tar.gz"
CHECKSUM_FILE="sha256sums.txt"
DOWNLOAD_URL="https://github.com/${REPO}/releases/download/${VERSION}/${FILENAME}"
CHECKSUM_URL="https://github.com/${REPO}/releases/download/${VERSION}/${CHECKSUM_FILE}"

echo "Downloading mint ${VERSION} for ${TARGET}..."
mkdir -p "$INSTALL_DIR"

# Use temporary directory to download archive
TMP_DIR=$(mktemp -d)
trap 'rm -rf "$TMP_DIR"' EXIT

# Download arch-specific archive and checksums
$FETCH_CMD "$DOWNLOAD_URL" > "$TMP_DIR/$FILENAME"
$FETCH_CMD "$CHECKSUM_URL" > "$TMP_DIR/$CHECKSUM_FILE"

# Verify SHA-256 checksum
echo "Verifying checksum..."
EXPECTED_HASH=""
while read -r hash file || [ -n "$hash" ]; do
    case "$file" in
        "$FILENAME"|"*$FILENAME"|"./$FILENAME")
            EXPECTED_HASH="$hash"
            break
            ;;
    esac
done < "$TMP_DIR/$CHECKSUM_FILE"

if [ -z "$EXPECTED_HASH" ]; then
    echo "Error: Checksum for ${FILENAME} not found."
    exit 1
fi

if command -v sha256sum >/dev/null 2>&1; then
    ACTUAL_HASH=$(sha256sum "$TMP_DIR/$FILENAME")
    ACTUAL_HASH=${ACTUAL_HASH%% *}
elif command -v shasum >/dev/null 2>&1; then
    ACTUAL_HASH=$(shasum -a 256 "$TMP_DIR/$FILENAME")
    ACTUAL_HASH=${ACTUAL_HASH%% *}
elif command -v openssl >/dev/null 2>&1; then
    ACTUAL_HASH=$(openssl dgst -sha256 "$TMP_DIR/$FILENAME")
    ACTUAL_HASH=${ACTUAL_HASH##* }
else
    echo "Error: sha256sum, shasum, or openssl is required for verification."
    exit 1
fi

if [ "$ACTUAL_HASH" != "$EXPECTED_HASH" ]; then
    echo "Error: Checksum verification failed!"
    echo "  Expected: $EXPECTED_HASH"
    echo "  Actual:   $ACTUAL_HASH"
    exit 1
fi

# Extract verified archive
tar -xzf "$TMP_DIR/$FILENAME" -C "$TMP_DIR"
mv "$TMP_DIR/mint" "$INSTALL_DIR/mint"
chmod +x "$INSTALL_DIR/mint"

echo "Successfully installed mint to $INSTALL_DIR/mint"

# Verify whether path to mint is in $PATH
case ":${PATH}:" in
    *":$INSTALL_DIR:"*) ;;
    *) echo "Note: Add $INSTALL_DIR to your PATH to use mint globally." ;;
esac
