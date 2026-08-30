# VALIDADOR WHATSAPP :iphone: :heavy_check_mark: :snake:
##### [!!!] Valide se uma lista de telefones tem cadastro no WHATSAPP [!!!]


## O QUE É?
> Um validador que utiliza o whatsapp web para validar se um numero é ou não whatsapp, feito em python 3 :green_heart:

### COMO USAR?

Instale as dependências:

~~~cmd
pip install selenium webdriver-manager
~~~

Coloque os números em `numeros.txt` (um por linha — pode colar com parênteses e
traço, o script limpa). Depois rode informando **dois números que você já
conhece**: um que tem WhatsApp e um que não tem.

~~~cmd
python main.py --ddi 55 --calibrar-sim 5511999999999 --calibrar-nao 5511000000000
~~~

O resultado sai em `resultado.csv` (`numero,status`).

#### Por que a calibragem é obrigatória

O WhatsApp Web muda de HTML com frequência. Quando isso acontece, os seletores
param de encontrar o diálogo de "número inválido" — e um validador ingênuo
passa a **aprovar todo mundo em silêncio**, o que é pior do que não validar.

A calibragem gasta duas consultas provando que o detector ainda separa os dois
casos. Se ela falhar, o script para e diz o que ajustar, em vez de te entregar
uma lista sem sentido. Para pular por sua conta e risco: `--sem-calibrar`.

#### Os três resultados

| status | significa |
|---|---|
| `TEM` | a caixa de mensagem abriu |
| `NAO_TEM` | apareceu o diálogo de número inválido |
| `INDETERMINADO` | nenhum dos dois dentro do tempo — **não verificado** |

`INDETERMINADO` não é erro escondido: é a resposta honesta quando não deu para
saber. Se ele passar de 20% da lista, o script avisa que os seletores
provavelmente envelheceram.

#### Opções

| opção | padrão | para que serve |
|---|---|---|
| `--ddi` | `55` | código do país (use `1` para EUA/Canadá, etc.) |
| `--entrada` | `numeros.txt` | arquivo de entrada |
| `--saida` | `resultado.csv` | arquivo de saída |
| `--ate` | `25` | segundos de espera por número |
| `--pausa-min` / `--pausa-max` | `8` / `20` | intervalo aleatório entre consultas |
| `--sem-calibrar` | — | pula a calibragem (não recomendado) |

Rodar de novo com a mesma `--saida` **retoma de onde parou**: números já
gravados não são consultados outra vez.

### :warning: AVISO

Consultar muitos números desconhecidos em sequência é exatamente o padrão que o
antiabuso do WhatsApp procura, e a conta usada pode ser bloqueada. As pausas
aleatórias reduzem o risco, mas não o eliminam. **Use um número descartável,
nunca o número principal de um negócio.**

#### FEITO POR

:runner: Bruno Aparecido Alves

:game_die: [Linkedin](https://www.linkedin.com/in/brunoaparecidoalves/)

:e-mail: brunoaparecidoalves@gmail.com
