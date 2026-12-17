# HAM-VODKA-Lite 3.4 local | GTX 1650 de 4 GB

## Campo e Cache em 17/12/2026

Teste manual recomendado na 60 Campo 1080p. Atualizar o launcher, selecionar
60 e aguardar 30 segundos após carregar. Repetir o trajeto da 55 por três
minutos, incluindo grama à beira da pista e a ponte. Observar se objetos
pequenos ou grama aparecem abruptamente, se as texturas demoram a carregar
e se há pausas. Fechar normalmente. A 61 Cache 1080p permite isolar a mudança
de distância. Para retornar à referência original, escolher a 55.

### Evidência da 59

Na sessão das 19h22, 36 intervalos elegíveis somaram 188,556 s a 10,78 FPS.
A fila gráfica teve mediana de 90,11 ms. Nas 13 janelas de 7 mil desenhos
ou mais, a mediana foi de 104,07 ms e a taxa de 9,23 FPS. Nessas janelas
os desenhos com pixels 64ea0f3428db6a24 e 6539386abadf88c7 somaram mediana
de 8,24 ms. A associação a vegetação vem de retired_shaders.rs. Não está
comprovado que ambos respondam ao controle de grama. O pixel 3b8e20bfbc47af72
teve mediana de 5,14 ms nas 19 janelas onde apareceu entre os mais caros.
Seu material ainda é desconhecido. Nenhuma substituição aposentada foi reativada.

A RAM livre caiu a 159 MiB. O máximo das três leituras de memória da placa
nas janelas foi 4.518 MiB. Não prova falha de residência. Três pausas iniciais,
nenhuma registrada após 15 s. O usuário fechou a janela. Houve aviso de
suspensão incompleta, sem remoção registrada da GPU. A causa dos crashes
anteriores permanece aberta. A meta de 25 FPS requer 40 ms por quadro.
Estas mudanças tratam uma parte desse custo. Sem resultado em jogo da 3.4.

### Implementação

O patch cumulativo scripts/ham34-engine.patch parte da mesma exportação de
4b2ce96 usada para a 55. Na comparação dos fontes extraídos com a 3.2,
somente crates/larp-hle/src/settings.rs mudou. A 60 aplica HAM_DETAIL34=1
na escala de distância de 20%. Multiplica a distância já ajustada da grama
por 0,85 com piso 0,10 e o limiar de descarte por 1,08 com teto 4.
Campos desligados ou com substituição explícita são preservados. A 61
desliga o novo ajuste. A resolução de saída continua 1920×1080, FSR
960×544, nitidez 0,4, Shore e Combined. Mesmos efeitos, texturas, proteção
RT, filas, limiar 64, DRED e apresentação da 55. Sem geração de quadros.

Na 60 e 61 a retenção de texturas ociosas passa de 64 para 48 MiB, a
retenção de páginas de 64 para 32 MiB e o cache de descompressão de 96
para 80 MiB. São limites de cache. A economia efetiva depende do uso e
pode haver mais alocações ou descompressões.

scripts/ham_profiles.json, ham_panel.py, ham_cpu.py e ham_metrics.py
selecionam ham34 e registram os parâmetros. Conferir detail34,
unchanged_detail34, unconfirmed_settings, comparison_55 e after_first_15s.
A comparação por faixa de desenhos não iguala trajetos e a própria mudança
de descarte pode alterar a faixa. Comparar também a média geral e as pausas.
Testes de recarga e leitura em scripts/tests/test_ham_window.py.

### Verificações da 3.4

Backup target/ham-before-34.zip conferido, 59 perfis e ajustes comuns
preservados. Patch reaplicado e comparado byte a byte. Build frozen em
6 min 40 s com aviso do linker sobre vodka.lib e vodka.exp. Executável
HAM-Lite-3.4 em target/ham34/vodka.exe com SHA-256
`0F8BA56FFF28601A6AA0729FC397A14660774700CA4C9189DDA27C7668B1B41C`.
Conferidos caminhos de 55, 60 e 61, assinaturas das quatro DLLs e cópias.
Passaram 988 testes Rust e 56 Python. Dos 32 ignorados, sete passaram
na placa em oito execuções, inclusive recuperação FSR Full HD e esperas.
Restam 25 ignorados. Diagnóstico e 300 passagens sintéticas aprovados.
Na simulação com cópia do log da 55 o comparador indicou diferença zero
e recusou a 60 sem os marcadores. Não houve execução do jogo nem publicação.


# HAM-VODKA-Lite 2.5 | GTX 1650 de 4 GB

## Candidata de 17/12/2026 para 25 FPS

Usar **46 Equilíbrio 25**. O motor aceita o limite de 25 FPS além dos
valores anteriores. O orçamento é 40 ms por quadro. Na 45 a mediana
foi 87,1 ms e nenhum dos 23 intervalos chegou a 20 FPS. O perfil novo
ainda não foi medido em jogo. A causa das falhas de dispositivo permanece
em aberto. As sessões 43 a 45 terminaram por fechamento da janela.

O perfil 46 parte da 43. Mantém Combined, SDR, FSR 0,50 em 720p, escalas
de objetos e população, filas diretas, proteção RT e limiar 64. Nitidez
0,2. HAM_GRASS_TRIM=1 multiplica a distância da grama por 0,75 antes
dos limites existentes quando o ajuste automático está ativo. Desliga
tesselação de árvores e sombras de partículas e reduz sombras da grama.
Pode aumentar o aparecimento súbito de vegetação e realçar serrilhado.
A 47 usa o novo motor com teto de 25 e imagem da 43. Os 45 perfis
anteriores e opções comuns conferem com o backup. A 1 segue padrão
na instalação existente. Não foram alterados TDR, driver, saves ou caches do jogo.

### Reprodução e arquivos

A integração ae0e9df já continha conflitos em 17 arquivos. A distribuição
codex/ham-lite-2.5 usa a base 7ec990f347f567c77b788d82ec6cf45d25272227
da 43, sem misturar descritores da integração. Mudanças nos settings.rs
de larp-game e larp-hle, scripts/ham_profiles.json, ham_panel.py,
ham_metrics.py, ham_cpu.py e testes de janela e métricas. Instalação
com PREPARAR-HAM.cmd e scripts/ham_install.py. Documentação em README,
AGENTS.md e neste relatório. A distribuição omite diagnósticos privados,
backups e arquivos locais. Verificar o histórico separadamente antes
de tornar público um repositório privado.

Na árvore isolada, VODKA_BUILD_ID=HAM-Lite-2.5, cargo build --profile
ham21 --frozen -p larp -j 4. A pasta publicada localmente é target/ham25.
Executável SHA-256 E67B56FD690E56FB3BFB0B471E8BE93DF0D713C3DCC3D7765E74DA4A8B73A6B8.
O aviso do linker corresponde à criação de vodka.lib e vodka.exp.
O executável antigo ham21 manteve o hash. Quatro DLLs de ham21 com
assinaturas válidas e hashes conferidos no manifesto. 64 kernels sem DXR
verificados e 113 arquivos Combined idênticos aos da 43.

### Verificações sem executar o título

- cargo test --frozen -p larp-hle -p larp-game -p larp-gpu --lib
  --no-fail-fast -j 2 aprovou 284, 79 e 619 respectivamente, com 27
  ignorados e sem duplicar o subprocesso. Inclui ham25_rate_and_grass.
- Cinco ignorados passaram isoladamente na GTX 1650. Histórico FSR em
  720p com nitidez 0,2 e 0,1, validade da tabela de descritores, cópias
  pendentes e espera entre filas. O último exigiu repetir com
  LARP_DEFER_LISTS=0 apenas no teste. Restam 22 ignorados.
- Diagnóstico D3D12 e FSR aprovado. 300 passagens sintéticas em 720p
  sem RT nem FSR. O primeiro --check falhou antes da instalação do motor.
  Com o motor instalado, 37 testes Python passaram e 47 perfis validados.
- Em pasta de distribuição isolada foram verificados fontes via cargo
  metadata --frozen, cópia dos runtimes assinados, criação do launcher,
  seleção simulada de arquivo, --check dos dois perfis e reabertura do
  instalador. Corrigidos o caminho do fonte C# e a alternativa de caminho
  para Python. O download em máquina limpa não foi testado de ponta a ponta.

### Próximo teste

Em Atualizar, selecionar 46. Após carregar, aguardar 30 s e comparar
corredor, chão, janelas e vegetação. Dirigir pelo mesmo trecho por três
a cinco minutos, fechar e repetir na 47. Conferir nos resumos ham-25
o build, present_fps, reports_at_least_25fps, fps_by_draw_count,
pausas e remoção de GPU. Em caso de regressão, voltar à 1 na instalação
original. Não há evidência de 25 FPS sustentados até este teste.

## Opção 45 em 17/12 às 01h14

Sessão ham-23-times23-20261217-011440-505925, ham21 com tempos ligados.
Usuário achou 43, 44 e 45 muito parecidas. Mesma escala FSR, nitidez,
Combined e curva SDR. As três terminaram por fechamento da janela, com
aviso de suspensão incompleta e sem remoção da GPU.

| Perfil | Segundos elegíveis | FPS por apresentações | Mediana ms/quadro | Mediana desenhos/quadro | Pausas ≥ 200 ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| 43 | 114,901 | 14,59 | 70,35 | 3.735,5 | 4 |
| 44 | 104,019 | 12,74 | 78,8 | 6.963,5 | 3 |
| 45 | 121,183 | 11,96 | 87,1 | 7.226 | 2 |

Nenhum dos 65 intervalos teve média de 20 FPS. A 45 teve 11,13 FPS
nos 12 intervalos com 7.000 ou mais desenhos por quadro. Na 44 foram
12,24 FPS em nove e na 43 apenas dois intervalos nessa faixa. Carga
diferente e instrumentação impedem isolar o efeito da mudança nas filas.

Nos 23 relatórios cardzones imediatamente após linhas de FPS com pelo
menos 2.000 desenhos por quadro, mediana da fila gráfica de 84,49 ms,
22 acima de 50 ms. O intervalo entre listas teve mediana de 0,818 ms
e pico de 62,203 ms nas médias por janela. Não somar esses tempos ao
indicador de GPU do host (mediana 66,3 ms). Nenhum dos 37 registros de
ordenação indicou order_violations ou sent_with_unsent_dependency.

Investigar primeiro o par mesh adc5c689b0552cc2 e pixel 64ea0f3428db6a24,
mediana de 3,239 ms nos 20 relatórios em que aparece entre os mais caros.
Outro par recorrente foi 89a622617919c92a e 6539386abadf88c7, com
2,409 ms em 21 relatórios. Não há evidência de um único passe responsável
pela diferença até 50 ms. Separar a análise das pausas do custo contínuo.
A maior pausa da 45 foi de 1.722,4 ms com 1.053,8 ms em thin_wait_ms.
RAM livre mínima de 303 MiB e leitura final da placa de 4.131 MiB.
Manter 1 preservada, 43 para uso experimental e 45 para diagnóstico.

## Opção 44 em 17/12 às 01h10

Confirmado queue23 em ham21, mirror 1 e release_held 1. Usuário percebeu
fluidez semelhante à 43. Janela fechada manualmente, aviso de suspensão
incompleta ao sair e nenhuma remoção de GPU. Em 104,019 s elegíveis,
12,74 FPS, 0 de 20 intervalos a 20 FPS e três pausas de pelo menos 200 ms.
A maior durou 1.680,6 ms com 1.072,4 ms em thin_wait_ms. RAM mínima
disponível de 548 MiB e última leitura da placa de 4.106 MiB.

Na 44, 19 de 20 intervalos tiveram ao menos 5.000 desenhos por quadro,
contra 3 de 22 na 43. Não dá para atribuir a diferença de FPS às filas.
A mediana do tempo informado pelo motor como GPU nos intervalos com
2.000 ou mais desenhos foi 58,55 ms na 44 e 55,9 ms na 43. Para investigar
o orçamento de 50 ms, usar 45 Tempos no percurso da 44 e comparar com
a 43 no mesmo trecho. A coleta de tempos pode influenciar o desempenho.
Manter a opção 1 intacta.

## Opção 43 em 17/12 às 01h04

Confirmado flow23 em ham21, mirror 1, release_held 0, hitch_ms 200 e Combined.
Janela fechada pelo usuário, aviso de suspensão incompleta na saída, sem
remoção da GPU. Em 114,901 s elegíveis, 14,59 FPS e 0 de 22 intervalos
a 20 FPS. Quatro pausas de pelo menos 200 ms, maior de 1.561 ms com
1.040,3 ms em thin_wait_ms. RAM disponível mínima 103 MiB, mediana
1.625 MiB e 34 de 57 amostras abaixo de 2 GiB. Última leitura da placa
3.626 MiB, pressão máxima 4. Sem causa estabelecida para as pausas.

A 1 das 23h58 teve 13,92 FPS em 599,995 s. Na faixa de 2.000 a 4.999
desenhos por quadro, a 43 teve 14,56 contra 14,73 da 1. Só três intervalos
da 43 passaram de 4.999. Manter a 1 como referência e comparar a 44 no
mesmo percurso da 43 para isolar a mudança de filas.

## Teste 2.3 em 17/12/2026

Abrir HAM-VODKA-Lite.exe, clicar em Atualizar e selecionar **43 Fluxo 2.3**.
A 1 permanece padrão. Aguardar 30 s após carregar, conferir piso e corredor,
alternar a luz e dirigir pela mesma rua por 3 a 5 minutos. Fechar normalmente.
Comparar logs ham-23-flow23, pausas de 200 ms, remoção e fps_by_draw_count.
Se travar, guardar o log e voltar à 1. Não iniciar o título automaticamente.

A 43 usa o mesmo ham21 da 1, com imagem, filas, DRED e limite 64 preservados.
Ativa LARP_OPT_VIEW_MIRROR=1 para evitar escritas repetidas na tabela de
strides, com custo extra de RAM. LARP_OPT_RELEASE_HELD=0 mantém a política
original. LARP_HITCH_MS=200 reduz o volume de logs e perde detalhes de
pausas menores, mantendo o corte do resumo. A 44 liga apenas a alternativa
de liberação das filas em relação à 43. A 45 adiciona somente tempos de GPU
à 43 e pode custar FPS. Nenhuma das três foi medida no jogo.

### Evidências e limites

Na opção 1 de 16/12 às 23h58, 115 intervalos somaram 599,995 s e 13,92 FPS.
Nenhum atingiu 20 FPS. Houve 34 pausas registradas e nenhuma remoção.
Por desenhos por quadro, 14,73 FPS entre 2.000 e 4.999, 12,56 entre 5.000
e 6.999 e 11,16 a partir de 7.000. A correlação não isola CPU ou GPU.
A sessão completa das 21h02 registrou 13,75 FPS em 624,985 s e cinco pausas.
Entre essas sessões, cinco resumos da 1 registram 0x887A0006. Um mostra
ExecuteIndirect e quatro mostram Dispatch, com três shaders distintos.
0c028454b58543f0 aparece duas vezes. Esses pontos de interrupção não
comprovam a causa. Seguimos investigando filas, carga e pressão de memória.

### Validação e reversão

Branch codex/fluxo23 a partir de ae0e9df. Alterados scripts/ham_profiles.json,
scripts/ham_panel.py, scripts/tests/test_ham_window.py, AGENTS.md e este relatório.
Painel com três ou quatro colunas para acomodar 45 opções. Backup verificado
HAM-backup-before-flow23-integration.zip. Os 42 perfis e ajustes comuns são
iguais aos anteriores. Selecionar 1 para reverter o experimento.
Sem porte ou recompilação do motor. SHA-256 de target/ham21/vodka.exe
C03A286AD34766C789F9F3A49D80D7564F6C101A5090C747F490896796C8EF39.

Passaram 36 testes Python, incluindo recarga, lançamentos simulados e --check.
Validados caminhos e conjuntos de shaders dos 45 perfis. Diagnóstico e
300 passagens sintéticas 720p sem FSR ou RT concluídos no ham21.
Os registros anteriores ham23-gpu e ham23-hardware mostram 619 testes
aprovados, 25 ignorados e 11 execuções isoladas aprovadas. Não repetimos
a suíte Rust após a integração. Sem ganho de FPS ou estabilidade comprovado.

## Histórico da versão 2.2

## Ensaio de imagem e desempenho de 16/12/2026

**Começar pela opção 40 — Equilíbrio 2.2.** A opção 1 continua usando
ham21 e permanece selecionada em uma abertura nova. Atualizar preserva
a seleção atual. O motor experimental fica em target/ham22. Para desfazer
o teste, fechar o jogo e voltar à opção 1. Não alterar o settings.ini.

| Opção | Ajustes em relação à 1 | Resolução interna prevista | Nitidez FSR |
|---|---|---:|---:|
| 1 | Referência de estabilidade, ham21 | 640×368 | 0,1 |
| 40 | Redução de efeitos secundários, ham22 | 640×368 | 0,2 |
| 41 | Mesmos efeitos da 40, escala 0,54 | 688×384 | 0,2 |
| 42 | Efeitos da 1, ham22 | 640×368 | 0,2 |

O motor 2.2 usa as opções gráficas já mapeadas na base local. A 40 e a
41 solicitam qualidade baixa para sombras na grama, volumetria e sua
iluminação. Desligam sombras de partículas, tesselação de árvores e a
opção de resolução volumétrica sem limite. Não se sabe quais já estavam
nesses valores nas cenas reais. Os efeitos podem perder detalhes, sobretudo
na vegetação e na névoa. Não houve redução da distância, das densidades,
da resolução de saída ou do nível de textura. Mantidos os shaders Combined,
a curva SDR, a luz principal, o detiling CPU, o limiar de 64 listas, a fila
direta, os marcadores, a proteção RT e o teto de 20 FPS.

O FSR já fazia a etapa de nitidez na 1. A 40 eleva o parâmetro sem outra
passagem de imagem. Pode acentuar ruído e serrilhado. A 41 usa cerca de
12,2% mais pixels internos após o arredondamento em blocos de 16. Pode
custar FPS e VRAM. A 42 controla as mudanças nos efeitos da 40.

Na referência de 20h24, 18 intervalos deram medianas de 72,0 ms por
quadro, 13,15 ms de preparação e 51,7 ms reportados na GPU. Os tempos
podem se sobrepor. Para 20 FPS, o orçamento é de 50 ms. Não há medição
da 2.2 em jogo.

### Como medir

1. Abrir o iniciador, clicar em Atualizar e selecionar 40 manualmente.
2. Esperar 30 s após carregar e repetir o trajeto do posto até a ponte
   por dois a três minutos. Observar placas, cabos, brilho nas bordas,
   vegetação, sombras e neblina. Evitar passar parte do teste no mapa.
3. Fechar pela janela normalmente e verificar logs/ham-22-balance22-*.summary.json.
   Confirmar engine_build HAM-Lite-2.2, relay.limit 64, indirect_profile_loaded
   combined, fsr_max_render e effects_at_start. Cada efeito reconhecido traz
   o valor escrito e o valor anterior no primeiro bloco de configurações.
   Não equivale a provar que um passe ficou mais barato ou mudou na tela.
4. Comparar present_fps, reports_at_least_20fps, median_draws, duração,
   pausas e remoção de dispositivo em trajetos parecidos. Testar 41 se
   a imagem continuar imprecisa e houver margem de desempenho. Usar 42
   para investigar perdas de qualidade nos efeitos da 40.

### Arquivos e isolamento

Backup HAM-backup-stable-before-22.zip verificado com 70 arquivos.
Cargo.toml separa o build. crates/larp-game/src/settings.rs expõe cinco
opções existentes e crates/larp-hle/src/settings.rs aceita apenas escolhas
nomeadas dessas opções. Nenhum novo endereço foi incluído. O teste
em crates/larp-gpu/src/fsr/history_tests.rs cobre as duas resoluções.
scripts/ham_panel.py, ham_profiles.json e ham_cpu.py selecionam o motor.
scripts/ham_metrics.py e ham_cpu.py registram os efeitos e a mediana de
desenhos. Os testes correspondentes estão em scripts/tests/test_ham_window.py,
test_ham_metrics.py e test_ham_cpu.py. Nenhum porte adicional do upstream.

### Validação da 2.2 sem abrir o título

- Build otimizado ham22 em 6min43s. SHA-256 de vodka.exe
  `5535f79277ec0539218a56e8280eed60a32e63ecb1eb57a6e38e69540281bcf0`.
  As quatro DLLs de origem tiveram assinaturas válidas e as cópias foram
  comparadas por hash. O linker informou a criação de vodka.lib e vodka.exp.
  O Cargo precisou copiar arquivos incrementais quando não pôde criar links.
- Check de todos os alvos e 1.366 testes Rust passaram. Dos 37 ignorados,
  13 passaram separadamente na GTX 1650. Restam 24, inclusive o detiling
  GPU intermitente que segue desativado nos perfis novos. A validação em
  memória sintética conferiu os cinco campos de efeitos e os bytes vizinhos.
- Na recuperação de histórico FSR a 0,2 de nitidez, os dois quadros de
  controle diferiram do reset explícito em 2.559 e 2.835 pixels RGB a
  640×368, e 2.551 e 2.905 a 688×384. Após recuperação, zero diferenças.
  Os 50 ms são entrada do ensaio. O diagnóstico D3D12 e 300 passagens
  sintéticas a 720p sem FSR e RT também passaram.
- 35 testes Python passaram. Verificados 42 conjuntos de 113 arquivos,
  atualização com a 1 selecionada, lançamento simulado, caminho salvo,
  ID do novo motor e seleção da 40. Os 39 perfis anteriores e os ajustes
  comuns coincidem com o backup. O hash do motor ham21 permanece igual.
  A releitura das sessões 31, 33 e 38 preservou as métricas anteriores.

## Testes manuais da 2.1 em 16/12

Referência escolhida pelo usuário em 16/12/2026 após o teste das 20h24
na 38, salva em **1 — Estável 16/12/2026**. Mesma configuração da 38,
com a antiga 1 em 39. O botão Atualizar preserva a seleção. O perfil 31
permanece como controle da fila. Evitar repetir 33 por ora.

| Perfil | Início | FPS | Segundos medidos | Pico de listas | Encerramento |
|---|---|---:|---:|---:|---|
| 31 | 20h11 | 11,41 | 125,990 | 96 | Janela fechada, suspensão incompleta, sem remoção |
| 33 | 20h21 | 11,92 | 23,405 | 130 | Queda relatada e 0x887A0006 |
| 38 | 20h24 | 14,33 | 93,186 | 98 | Janela fechada, suspensão incompleta, sem remoção |

Na 38, cinco pausas de 200 ms ou mais entre 20h25min41s e 20h26min04s,
máxima de 1,1 s. Última leitura da placa de 3.595 MiB. Nenhum dos 18
intervalos elegíveis sustentou média de 20 FPS. O vídeo de 27 s mostra
a picape na ponte sem congelamento prolongado visível. Sem sincronização
exata da câmera com o registro. A sessão não isola a causa da melhora.

Na 33, às 20h22min55s, o relay esperou 5.827 ms pela fence gráfica
10663. Ambas as leituras de conclusão retornaram u64::MAX. Às
20h22min59s o motor reportou 4 submissões e 98 listas, sem falha de
página registrada. Submissão 9885, lista 21, Dispatch 156/249,
40×23×1, base 0, compute 0c028454b58543f0. O arquivo stripped_gone.rs
associa o hash a CS_ShadowUnifiedClearRaster. O comando 154 no mesmo
intervalo entre barreiras usou 07f451a14b13fecb. O marcador localiza a
interrupção, sem provar qual comando causou a falha. A queda também
ocorreu com detiling CPU e bem menos de 256 listas reportadas.
As durações não permitem concluir ganho de FPS com 96 listas.

## O que aconteceu na opção 18

O usuário relatou uma partida fluida a 10–12 FPS depois de remover o MSI.
O registro das 19h53 confirma a média de 11,54 FPS. Às 19h58min02s o
Windows registrou nvlddmkm 153. Às 19h58min09s o motor registrou perda do
dispositivo 0x887A0006. Não há horário confiável do clique de fechar.
Não é possível afirmar que houve um crash visível durante a partida ou
que o MSI causou ou resolveu o problema.

O cabeçalho light20 e o identificador do processo confirmam HAM-Lite-1.5.
A opção 18 usa target/ham15/vodka.exe. A 28 usa target/ham19/vodka.exe.
O cargo build --release manual gerou target/release/vodka.exe, que esses
dois perfis não executam. Seu SHA-256 começa com E71D2CDCB7A14BFA.
O host.rs manual diferia de host.rs.backup exclusivamente pelo 256 → 64.

## Histórico de 16/12/2026 em horário local

| Início | Perfil | FPS por apresentações | Segundos medidos | Pausas ≥200 ms | Listas na falha | Dispatch |
|---|---|---:|---:|---:|---:|---|
| 17h57 | 27 | 11,36 | 120,6 | 18 | 269 | 695/715 |
| 18h05 | 28 | 9,46 | 166,6 | 4 | sem remoção | — |
| 18h16 | 18 | 11,83 | 105,6 | 3 | 263 | 396/411 |
| 19h23 | 28 | 14,74 | 15,5 | 2 | 273 | 1/4 |
| 19h26 | 28 | 13,63 | 187,1 | 4 | 283 | 1/4 |
| 19h31 | 18 | 12,37 | 15,5 | 1 | 271 | 458/473 |
| 19h53 | 18 | 11,54 | 188,9 | 4 | 273 | 317/332 |

As sete sessões tiveram zero intervalos elegíveis com média de 20 FPS.
O filtro exige 2.000 desenhos por quadro. Os percursos e as durações
diferem. A medição das 19h53 terminou com última leitura de 4.102 MiB
na placa. O mínimo de 70 MiB livres na RAM ocorreu às 19h54min43s.
Perto do evento do driver havia 1.446 e 1.457 MiB livres. Existe pressão
de memória, mas o mínimo de RAM não coincidiu com a falha.

## Hipóteses e auditoria

**Causa raiz ainda em aberto.** Nas quatro sessões das 19h, o evento
153 precedeu a remoção em cerca de sete segundos. Havia 12 submissões
reportadas, sem falha de página registrada. A contagem inclui trabalho
que pode ter terminado antes da remoção. Não prova 12 submissões bloqueadas.
O número de listas oscila em torno do antigo limiar porque o envio de
um lote é indivisível e o teste do limite vem depois dele.

Na 18 o DRED apontou três vezes para um Dispatch a 15 comandos do fim.
Na 28 as duas listas curtas das 19h incluem os pipelines de compute
577248728544d74b e 09a73f5bcb3ee2e8. Não havia marcador que vinculasse
um dos dois ao comando. Na 27 havia marcador 8cb27ccf2d50c606. A última
operação observada não é necessariamente a origem da falha.

O relay lê as fences das duas filas. landable respeita o prefixo concluído,
inclusive nas escritas intercaladas. O relay solta a trava da fila antes de
aguardar o evento. relay_land consulta GetDeviceRemovedReason antes de
processar os voos, pois uma fence pode parecer concluída após a remoção.
Os envios retêm listas, referências de recursos, intervalos de cópias e
leituras pendentes. FINISHED é publicado após o trabalho de conclusão.
O lander recicla listas já entregues. O limite não mede bytes, listas já
entregues aguardando reciclagem ou toda a memória usada pelo driver.

Não foi comprovado deadlock, corrida ou reutilização antecipada. A 18
registrou compute assíncrono habilitado. A 28 usa segunda fila direta e
listas separadas, sem combinação de barreiras entre listas. Falhas nos dois
caminhos não isolam regressão nessas mudanças, no shader Interior ou no
cache. O teste 38 separa o tipo de fila mantendo o restante da 31.
Preservados o protocolo de fences, as barreiras e a proteção RT. A v0.7.3
local ainda usa 256 e a mesma regra de prefixo. Nenhum novo porte de
detiling, orçamento indireto ou descritores foi misturado a este ensaio.

## Implementação e reversão

- Cargo.toml adiciona um perfil isolado ham21 que herda release.
- crates/larp-gpu/src/host.rs lê LARP_LATE_MOST uma vez por processo.
  Aceita 32, 64, 96, 128 e 256. Ausência ou entrada inválida usa 64.
  A espera termina abaixo do limiar. A cópia interna de apresentação
  entra na contagem, mas não recebe uma espera adicional. As janelas
  registram pico, ativações da condição e tempo de espera. Uma espera
  de fence do relay de pelo menos 200 ms registra fila, alvo e leituras
  após a espera. Uma falha antes do relatório pode truncar a última janela.
- crates/larp-gpu/src/draw.rs marca Dispatch direto do título no motor
  otimizado, inclusive cada parte de uma grade dividida, com grupos XYZ,
  base X e nome do pipeline. HAM_DISPATCH_MARKERS=1 requer DRED ativo.
  Não cobre todo trabalho interno ou indireto. Marcadores podem custar FPS.
- scripts/ham_metrics.py e scripts/ham_cpu.py registram no resumo os campos
  engine_build, relay, removal_queue e, quando identificáveis, compute_shader,
  groups e base_x em partial_command. Não exportam texto livre dos marcadores.
- scripts/ham_panel.py e scripts/ham_profiles.json selecionam o executável
  por perfil. scripts/tests/test_ham_cpu.py, test_ham_metrics.py e
  test_ham_window.py verificam o caminho, a leitura dos dados e a seleção.
- Backup HAM-backup-v20-before-relay21.zip verificado, 68 arquivos.
  Para voltar ao motor anterior, escolher 18 ou 28. O limite 256 no
  motor novo não equivale a voltar à versão anterior. Preservados o
  release manual, os BATs, os saves, os caches do título e o TDR.
- .gitignore exclui o backup manual da raiz. AGENTS.md e os dois
  relatórios registram a entrega.

## Validação sem executar o jogo

O build otimizado levou 7min06s. SHA-256 de target/ham21/vodka.exe
`c03a286ad34766c789f9f3a49d80d7564f6c101a5090c747f490896796c8ef39`.
Conferidos identificador HAM-Lite-2.1, quatro assinaturas e hashes das
cópias dos runtimes locais, incluindo licenças. O caminho selecionado foi
testado com criação simulada do processo, sem abrir o jogo.

- Cargo check passou. A suíte Rust aprovou 1.364 testes, com 35 ignorados
  e sem duplicar o subprocesso HLE. Os três testes novos verificam limites,
  ultrapassagem por lote e ordem de conclusão entre duas filas. O Cargo
  copiou arquivos incrementais onde não conseguiu criar links físicos.
  O linker informou a criação de vodka.lib e vodka.exp.
- Dos 35 ignorados, 12 foram executados separadamente na GTX 1650.
  Todos passaram na repetição completa, incluindo FSR, sincronização,
  buffers, descritores e leituras. Restaram 23 ignorados. **Um dos 12
  teve falha intermitente** na primeira rodada e em 2 de 20 tentativas
  isoladas. Em gpu_matches_cpu_detile_byte_for_byte, textura sintética
  1024×1024, 8 B, swizzle 10, linha 81, byte 121 (índices de base zero),
  a leitura retornou 0 em vez de 64. O teste inclui upload, shader,
  cópias e leitura de volta. Ele não identifica sozinho o estágio com
  defeito nem prova falha física ou ligação com o erro 0x887A0006.
  Oito testes de reorganização de texturas na CPU passaram em 20 rodadas
  cada. Usar a CPU pode aumentar o tempo de preparação.
- Diagnóstico no executável final passou em D3D12, SM 6.6, Enhanced
  Barriers e FSR. RT Tier 0. O benchmark completou 300 passagens
  sintéticas em 1280×720 sem FSR ou RT. Não mede FPS de jogo.
- Passaram 33 testes Python, incluindo o EXE com --check. Conferidos os
  38 perfis, seus 113 arquivos por conjunto, caminho salvo, igualdade
  dos 30 anteriores e atualização simulada com 18 selecionada.

## Procedimento de referência da 31

1. Abrir HAM-VODKA-Lite.exe ou clicar em Atualizar. Conferir v2.1 e
   selecionar **31 — Listas 64**. Atualizar mantém a seleção anterior.
2. Aguardar 30 segundos depois do carregamento. Passar pelo corredor,
   alternar a luz, dirigir pela mesma rua e pela ponte por três minutos.
   Se ocorrer uma falha, não é preciso insistir. Anotar se o congelamento
   veio antes ou depois do comando de fechar. A gravação é opcional.
3. Fechar normalmente. Conferir em logs/ham-21-relay64-*.summary.json
   engine_build igual a HAM-Lite-2.1, relay.limit 64, peak_lists, hits,
   wait_us, removal_queue, partial_command e present_fps. O cabeçalho
   do log deve conter engine ham21, detile_gpu 0 e late_most 64.
   A média alvo é 20 FPS com 50 ms por quadro, ainda não demonstrada.

| Opção | Limiar | Comparação |
|---|---:|---|
| 31 | 64 | Imagem da 18, texturas elegíveis reorganizadas na CPU |
| 32 | 32 | Mais contenção da fila |
| 33 | 96 | Menos contenção |
| 34 | 128 | Menos contenção |
| 35 | 256 | Controle no limiar original, mesmo motor da 31 |
| 36 | 64 | Conjunto visual e opções da 28 com detiling GPU |
| 37 | 64 | Troca apenas o detiling da 31 para GPU |
| 38 | 64 | Troca apenas compute da 31 para segunda fila direta |

Comparar 31 com 35 para isolar o limiar. A comparação com 18 também
muda o motor e os marcadores. A opção 37 é um controle experimental,
de prioridade menor devido à divergência intermitente. A primeira rodada
precisa apenas da 31. Nenhum perfil foi comprovado estável em jogo.
