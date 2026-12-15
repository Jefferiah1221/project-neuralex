#!/bin/sh
# Self-contained desktop hosts. Call from the project root.
set -eu
out="${1:-out}"
mkdir -p "$out"
export CGO_ENABLED=0
go test . ./internal/...
go vet . ./internal/...
GOOS=js GOARCH=wasm go build -trimpath -buildvcs=false -ldflags="-s -w" -o "$out/bot.wasm" ./cmd/portable
cp "$(go env GOROOT)/lib/wasm/wasm_exec.js" "$out/wasm_exec.js"
cp "$(go env GOROOT)/LICENSE" "$out/Go-LICENSE.txt"
for arch in arm64 amd64; do
  GOOS=darwin GOARCH="$arch" go build -trimpath -buildvcs=false -ldflags="-s -w" -o "$out/MarketMind-$arch" .
  exe=MarketMind.exe
  if [ "$arch" = "arm64" ]; then exe=MarketMind-arm64.exe; fi
  GOOS=windows GOARCH="$arch" go build -trimpath -buildvcs=false -ldflags="-s -w -H=windowsgui" -o "$out/$exe" .
done
