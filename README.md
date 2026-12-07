# Digital Twin CODESYS + Godot

Prova de conceito de uma arquitetura de Digital Twin de baixo custo de licenciamento: um braço robótico articulado de seis juntas, controlado por um CLP virtual no CODESYS e representado em 3D na engine open source Godot, com comunicação bidirecional por sockets TCP/IP.

Código do artigo de TCC "Arquitetura de baixo custo para Digital Twin na automação industrial: prova de conceito com o CODESYS e a engine Godot" (Engenharia Elétrica, UNIFATEC, 2026).

## Requisitos

- CODESYS Development System V3.5 SP21 Patch 5 com CODESYS Control Win V3 x64 (funciona em modo de demonstração, que encerra o runtime a cada 2 h) e a biblioteca SoftMotion.
- Godot 4.1.2 stable, edição .NET (mono), com o .NET SDK 6 ou superior.
- Python 3 com matplotlib, apenas para a análise.

## Como executar

1. Abra `codesys/v3_articulated_robot/DigitalTwin_ArticulatedRobot_Experiment.project` no CODESYS, faça login no Control Win V3 local e inicie a aplicação. O CLP abre um servidor TCP na porta 50003.
2. Abra `project.godot` no Godot e execute a cena principal (`articulated_robot_scene.tscn`). O Godot conecta como cliente em 127.0.0.1:50003.
3. Comande o robô pela botoeira no canto superior direito da cena (Partida, Parada, Emergência, Rearme, Injetar falha) ou pelas teclas F1 a F5.

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `codesys/v3_articulated_robot/` | Projeto CODESYS e os POUs exportados em texto (`pous_experiment/`) |
| `codesys/tools/` | Scripts para exportar e aplicar POUs pelo CODESYS em modo headless |
| `Scripts/` | Scripts C# do Godot: comunicação TCP, dados, executor de ensaios e registro em CSV |
| `models/` | Modelos 3D do robô, da esteira e da fábrica (`blender/make_factory.py` gera a fábrica) |
| `analysis/` | Cálculo das métricas e geração das figuras |
| `data/results/` | Tabelas, figuras e resumo dos resultados apresentados no artigo |

## Reproduzir os ensaios

São duas etapas: o Godot executa os ensaios e grava os CSVs (C#), e dois scripts em Python geram as tabelas e as figuras.

### 1. Coleta (Godot, `Scripts/ExperimentRunner.cs`)

Com o CLP rodando, inicie o Godot pela linha de comando (os argumentos vêm depois de `--`). O executor aplica sozinho a sequência de comandos (partida, injeção de falha, rearme, emergência, parada) e grava um CSV por execução (via `Scripts/ExperimentLog.cs`) em `data/runs/`, ou na pasta indicada em `--out=<caminho absoluto>`.

Matriz de ensaios (trajetórias T1 e T2, períodos de 10, 20, 50 e 100 ms, 10 execuções de 60 s):

```
Godot_v4.1.2-stable_mono_win64_console.exe --path . -- --experiment=matrix --trajectories=1,2 --periods=10,20,50,100 --runs=10 --duration=60
```

Execução longa (um arquivo `LONG_T1_P20_*.csv`; `--duration` em segundos):

```
Godot_v4.1.2-stable_mono_win64_console.exe --path . -- --experiment=long --trajectory=1 --period=20 --duration=7200
```

Acrescente `--quit` para fechar o Godot ao terminar. Na operação manual (botoeira ou F1 a F5) não há gravação. O arquivo é gravado em blocos de 64 KB; não o abra no Excel durante a execução.

### 2. Tabelas (`analysis/analyze_experiments.py`, só biblioteca padrão)

```
python analysis/analyze_experiments.py data/runs data/results
```

Gera `tabela1_rtt.csv`, `tabela2_erro_angular.csv`, `tabela3_estados_falhas.csv`, `latencia_comandos.csv`, `per_run.csv` e `resumo.md`.

### 3. Figuras (`analysis/make_figures.py`, requer Matplotlib)

```
python analysis/make_figures.py data/runs data/results/figuras
```

Gera `fig_rtt_periodo.png` e `fig_execucao_longa.png`.

Os CSVs brutos (cerca de 160 MB) não estão no repositório; os resultados processados estão em `data/results/`.

## Licença

MIT. Veja `LICENSE`.

O addon `addons/orbit-controls` é de Luca Junge (Godot Asset Library) e mantém a licença do autor.
