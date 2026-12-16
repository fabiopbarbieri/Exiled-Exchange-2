# Instrumentação nativa do Exiled Exchange 2

Esta revisão registra a falha da N-API antes do aborto original; não corrige nem
suprime o crash. O patch exige `uiohook-napi` 1.5.4 e verifica o SHA-256 do arquivo
original e do resultado. Os três caminhos de `napi_define_properties` são cobertos:
teclado, mouse e roda. O caminho de sucesso não escreve logs.

## Registro

O helper C captura imediatamente `napi_get_last_error_info`, copia a mensagem em
buffer limitado e escreve diretamente em stderr antes de `napi_fatal_error`.
Inclui horário UTC em milissegundos, PID, identificador pthread, operação, status
numérico e nome, status da consulta de detalhes, código do engine, categoria do
evento e estado do worker. Não consulta valores JavaScript, não limpa exceções e
não registra teclas, coordenadas ou clipboard. A mensagem é o diagnóstico nativo
da N-API, não o texto de uma exceção JavaScript.

O launcher mantém stderr em
`${XDG_STATE_HOME:-$HOME/.local/state}/exiled-exchange-2-omarchy/`.
Cada sessão tem `.log` e, após rotação, `.log.1`, com até 2 MiB por segmento.
Mantém dez sessões recentes e preserva sessões ainda ativas. Arquivos têm modo
0600; diretórios novos, 0700. A identificação inicial informa o PID do aplicativo;
o aplicativo acrescenta suas versões, revisão do diagnóstico e ciclo de vida.
Se o destino não puder ser aberto ou uma escrita falhar, stderr é usado como
fallback e o aplicativo continua. Os logs podem incluir mensagens que o aplicativo
já emitia em stderr; a instrumentação não adiciona captura de entrada pessoal.
Não há aumento do limite de coredump nem envio remoto.

## Build

Selecione Node 24 com headers instalados, compilador C, bibliotecas X11 de
desenvolvimento, Python, makepkg/fakeroot e dependências do PKGBUILD. Execute:

```sh
bash packaging/arch/build.sh
```

O script cria uma cópia em `dist/arch-build.*`, instala dependências pelos lockfiles,
roda lint/build/testes, aplica o patch e recompila o addon. O prebuild linux-x64 é
substituído pelo resultado antes do electron-builder. A montagem recusa um pacote
sem o marcador nativo `exiled-native-diag-v1`. O arquivo final é
`exiled-exchange-2-omarchy-1.0.101-1-x86_64.pkg.tar.zst`.

`assemble.sh` é uma etapa interna para uma árvore já validada. Não executa os
testes. O manifesto registra commit, estado Git, lockfiles, hash do módulo e
hash do snapshot de fontes. `makepkg` empacota o payload local com SHA-256 fixado,
sem instalar dependências ou usar sudo. O launcher preserva X11, perfil XDG
isolado, desktop ID e `--no-updates`.

## Validação e limites

```sh
cd main
npm run test:diagnostics
ELECTRON_RUN_AS_NODE=1 EXILED_TEST_RUNTIME="$PWD/node_modules/electron/dist/electron" \
  python3 tests/test-native-diagnostics.py
cd ..
python3 packaging/arch/test-launcher.py
```

O harness gera `napi_invalid_arg` de uma chamada real da N-API, verifica o registro
antes de SIGABRT e cobre indisponibilidade dos detalhes e do stderr. Os processos
de teste desativam coredumps dentro do addon, após exec. Eles não iniciam hooks.
Testes do launcher cobrem retenção, rotação, permissões, código de saída e fallback.

Ainda é necessário verificar atalhos/overlay e encerramento do PoE2 em uso real.
Passar nos testes não comprova a causa original nem ausência de novos crashes.
Para a próxima ocorrência, correlacione o PID de `exiled-native-diag-v1` com o
journal; preserve os dois segmentos da sessão. O status pode indicar a classe da
falha sem revelar sozinho seu gatilho.

## Instalação e reversão

Antes de instalar, preserve o pacote da revisão anterior e confira o candidato
com `pacman -Qip` e `pacman -Qlp`. Instale a revisão nova com `sudo pacman -U`.
A sessão já aberta continua com o binário anterior até ser encerrada e reaberta.
Reverta com `sudo pacman -U <pacote-da-revisao-anterior>`; o perfil permanece separado
e os logs não são apagados. Não substitua arquivos avulsos em `/opt`.

## Revisão 4: encerramento do hook

`HookLifecycle` impede início após `before-quit` e para o hook uma única vez.
O aplicativo cancela o timer de inicialização e verifica encerramento após as
operações assíncronas. Os eventos `hook-stop-started`, `hook-stopped` e
`hook-stop-failed` complementam os registros anteriores. Falha de parada é
registrada com seu erro e termina com código 1; não é apresentada como sucesso.
O addon nativo permanece com o comportamento e a instrumentação da revisão 3.

`npm run test:lifecycle` cobre saída normal, repetida, antes da inicialização e
falha da parada. Para testar o addon empacotado e o main real sob Electron:

```sh
EXILED_XVFB=/usr/bin/Xvfb bash packaging/arch/build.sh
# Ou, para uma árvore main já construída:
EXILED_XVFB=/usr/bin/Xvfb bash main/tests/test-electron-shutdown.sh \
  dist/arch-build.XXXXXX/source/main dist/shutdown-tests
```

O runner cria seu próprio display X e perfis temporários. Dez ciclos verificam
entrega de teclado/mouse durante uso e descarte da fila após `stop()`. Cinco
execuções do main empacotado invocam o callback real Quit da bandeja com eventos
pendentes; outra encerra antes do timer inicial. Cada processo deve sair com
código zero. Isso não simula um clique físico na bandeja nem comprova atalhos,
overlay ou fechamento do PoE2 no desktop do usuário: esses aceites são manuais.

## Revisão 5: integração do upstream/dev

Base passa a ser `upstream/dev` (`0b6b65cb`, ainda 0.16.3): Electron 40.10.6,
`electron-overlay-window` 5.0.1, cópia do item só com Ctrl+C, X11 forçado também
no dev/AppImage e índices `.bin` gerados pelo plugin do Vite (o `build.sh` não chama
mais `make-index-files`). `uiohook-napi` continua fixado em 1.5.4 para o patch.
A troca do `electron-overlay-window` muda a base de comparação de crashes: overlay,
foco e transparência no Hyprland/XWayland precisam de novo aceite manual no PoE2.
