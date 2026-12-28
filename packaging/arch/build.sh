#!/bin/sh
set -e
pasta=$(cd "$(dirname "$0")" && pwd)
raiz=$(git -C "$pasta" rev-parse --show-toplevel)
versao=$(grep '^pkgver=' "$pasta/PKGBUILD" | cut -d= -f2)
pacote="soet-neo-$versao.tar.gz"
git -C "$raiz" archive --format=tar --prefix="soet-neo-$versao/" HEAD | gzip > "$pasta/$pacote"
cd "$pasta"
makepkg -f
