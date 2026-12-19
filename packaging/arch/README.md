# Pacote local para Arch/Omarchy

`exiled-exchange-2-omarchy` instala o app empacotado em `/opt/exiled-exchange-2-omarchy`, com comando em `/usr/bin`, entrada própria no menu e launcher que captura o stderr de cada sessão. Não depende de Electron global nem substitui o AppImage oficial.

Detalhes da instrumentação nativa, da validação e da reversão: [DIAGNOSTICS.md](DIAGNOSTICS.md).

## Construir

Na raiz do checkout, com Node 24 (o mise pode fornecer sem trocar o Node global):

```bash
mise exec node@24 -- bash packaging/arch/build.sh
# opcional: teste de encerramento sob Xvfb isolado
EXILED_XVFB=/usr/bin/Xvfb mise exec node@24 -- bash packaging/arch/build.sh
```

- `build.sh` empacota um snapshot do checkout em `dist/arch-build.XXXXXX/` (fora do controle do Git), roda `npm ci`, lint, build e testes do renderer e do main, aplica o patch de diagnóstico do `uiohook-napi` e gera o diretório Linux com o electron-builder.
- `assemble.sh` confere o marcador `exiled-native-diag-v1` no addon empacotado, monta o payload com `provenance.txt` (commit, estado do Git, versões e hashes) e roda `makepkg`.
- O PKGBUILD versionado é um template: o checksum do payload é substituído numa cópia.
- Mudanças distribuídas na mesma versão devem incrementar `pkgrel`.

Requer Arch x86_64, base-devel/makepkg, Git, Python 3, compilador C, headers do Node e acesso à rede para as dependências npm/Electron. O script não instala dependências nem usa sudo.

## Instalar e remover

Use o caminho exato do artefato gerado:

```bash
sudo pacman -U dist/arch-build.XXXXXX/exiled-exchange-2-omarchy-<versão>-<pkgrel>-x86_64.pkg.tar.zst
sudo pacman -R exiled-exchange-2-omarchy   # reverter
```

O launcher força X11 (`--ozone-platform=x11`), passa `--no-updates` e usa o perfil `${XDG_CONFIG_HOME:-$HOME/.config}/exiled-exchange-2-omarchy`. Os logs ficam em `${XDG_STATE_HOME:-$HOME/.local/state}/exiled-exchange-2-omarchy/`. Remover o pacote preserva perfil e logs. O pacote não traz `app-update.yml`: para atualizar, reconstrua e reinstale.

## Histórico

- 0.16.3-2 (07/09/2026): primeira versão, build a partir do código-fonte dentro do PKGBUILD (substituída).
- 0.16.3-3: instrumentação nativa e launcher com log.
- 0.16.3-4: `HookLifecycle` (para o hook no `before-quit`).
- 0.16.3-5: integração do `upstream/dev` de 08/12/2026 (overlay 5.0.1, cópia sem Alt, Thai, correções de parser).
- 1.0.101-1 (16/12/2026): integração do `upstream/master` v1.0.101 (dados de itens e stats atualizados, traps como arma, assassin coin).
- 1.0.101-2 (18/12/2026): link do Craft of Exile sem a seção "You cannot use this item", que impedia o import no beta.
- 1.0.101-3 (19/12/2026): price check usa a posição do mouse do `uiohook`; no XWayland, o Electron podia devolver uma posição antiga e abrir a janela do lado errado.
