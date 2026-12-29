---
name: ladrao-do-dia
description: Acha o que rouba o dia de uma pessoa ou equipe a partir de conversas exportadas do WhatsApp (.txt). Mede volume, horário de pico, mensagens fora do expediente, tempo de resposta, perguntas que se repetem e textos digitados de novo, e devolve um relatório com os 3 primeiros cortes e um plano de 7 dias. Use sempre que alguém mandar um .txt de conversa do WhatsApp, falar em "o que rouba meu tempo", "minha equipe não rende", "vivo no WhatsApp", "pensando em demitir", "cortar da folha", "contratar mais gente", "gargalo", "retrabalho", "perguntas repetidas", ou pedir para analisar conversas de atendimento, grupo da equipe ou grupo com cliente, mesmo que não diga a palavra skill.
license: MIT
metadata:
  author: "Tiago Dias · TWB"
  version: "1.0.0"
  idioma: pt-BR
---

# Ladrão do Dia

Antes de cortar alguém da folha, corte o que rouba o dia dessa pessoa. Esta skill lê conversas reais do WhatsApp e mostra, com número, onde o tempo está indo embora.

O dono de empresa costuma achar que o problema é a pessoa. Na maioria das vezes é o fluxo: a mesma pergunta respondida 30 vezes, o cliente cobrando "cadê?" porque ninguém avisa, o áudio de 3 minutos para dizer uma coisa, a aprovação que só o dono dá. O relatório separa uma coisa da outra.

## Antes de começar

1. Confirme que o arquivo é o .txt exportado pelo WhatsApp. Se a pessoa não sabe exportar, passe o caminho curto: abrir a conversa > três pontinhos (Android) ou nome do contato (iPhone) > Mais > Exportar conversa > **Sem mídia**. Pode ser grupo da equipe, conversa com cliente ou vários arquivos.
2. Pergunte só o que muda o resultado, em uma mensagem: quem é o dono e quem é da equipe (nomes como aparecem no WhatsApp), horário do expediente, se abre sábado e até que horas, e se quer nomes trocados por "Pessoa A, B, C". Se a pessoa não responder, siga com o padrão (segunda a sexta, 8h às 18h, sábado fechado; anonimizar só quando ela disser que vai mostrar para alguém). Se a própria conversa mostrar que a empresa abre no sábado, use isso e diga que usou.
3. Avise uma vez, em uma linha: a análise roda no computador dela, o script não usa internet e telefones e e-mails dos exemplos saem mascarados.

## Passo 1: medir com o script

Rode para cada arquivo:

```bash
python3 <pasta-da-skill>/scripts/ler_whatsapp.py "conversa.txt" --dono "Nome do Dono" --equipe "Nome1,Nome2" --inicio 8 --fim 18 --sabado-ate 12 --saida "<pasta-da-conversa>/medida.json"
```

Grave tudo (medida, legenda e relatório) na **pasta onde está a conversa**. Com vários arquivos, use um nome por conversa (`medida-grupo-equipe.json`, `medida-atendimento.json`).

Opções:
- `--dono` mede quanto a equipe espera o dono responder pedidos de aprovação ("posso?", "pode dar?", "aprova?"). É onde mais aparece gargalo em empresa pequena.
- `--anonimizar` troca por "Pessoa A, B, C" o nome de quem escreve, os nomes da equipe dentro das mensagens e o nome de cliente depois de "dona", "seu", "Sr.", "da", "do" e parecidos. A legenda (quem é quem) sai num arquivo `.legenda.json` separado, que é **só do dono**. A função da pessoa (atendimento, financeiro) pode aparecer no relatório só se o dono pedir, porque numa equipe pequena ela entrega quem é. Diga ao dono, em uma linha: trocar nomes protege o relatório se ele sair da empresa; dentro de uma equipe pequena, todo mundo se reconhece, inclusive o dono. Por isso o tom é sempre de processo, nunca de culpa.
- `--min-msg` e `--min-audio` mudam a suposição de minutos por mensagem e por áudio (padrão 0,5 e 1,5). Essa conta é **estimativa** e o relatório tem que dizer isso com essas palavras. No Android, áudio e foto vêm iguais (`<Mídia oculta>`): mostre a faixa entre `horas_no_periodo` e `horas_se_toda_midia_for_audio`.
- A conta de horas mede só ler e responder. Espera parada, volta à obra por retrabalho e ligação ficam fora. Diga isso quando o número parecer pequeno perto da dor que o dono sente: o ladrão maior costuma ser a espera, não a leitura.
- As categorias do script são por palavra-chave e servem para achar onde ler. Antes de usar uma categoria como prova, confira 5 exemplos na conversa.

Se o script não achar mensagens, abra as 20 primeiras linhas do arquivo, veja o formato da data e explique o que está diferente. Não invente números para preencher.

## Passo 2: ler o que o número não mostra

Abra o .txt e leia por amostra: o dia de pico inteiro (`dias_de_pico` no JSON), mais 3 trechos de dias diferentes. Procure:

- **Pergunta que tem resposta fixa** (horário, endereço, preço de tabela, prazo padrão, "como faço para..."). Vira mensagem pronta ou página de respostas.
- **Cobrança de status** ("cadê", "já saiu?", "previsão?"). Quase sempre é falta de aviso automático no momento certo.
- **Gargalo de aprovação**: a equipe parada esperando uma pessoa dizer "pode". Mostre quanto tempo leva.
- **Retrabalho**: "faltou", "de novo", "não era isso". Mostre a origem (pedido mal anotado, informação espalhada).
- **Áudio que devia ser texto** e texto que devia ser checklist.
- **Trabalho fora do expediente**: quem está pagando com a noite e o fim de semana.

Tudo que entrar no relatório tem que ter prova: um número do `medida.json`, uma contagem feita lendo a conversa (escreva "contei lendo a conversa") ou um trecho curto (com telefone, e-mail e nomes mascarados quando anonimizado). Sem prova, não entra. Mensagem em feriado (`mensagens_em_feriado_nacional`) também é achado.

## Passo 3: entregar o relatório

Use sempre esta estrutura, em português simples, frase curta, sem jargão:

```markdown
# O que rouba o dia: [nome da conversa ou da equipe]
Período: [data] a [data] · [N] mensagens · [N] áudios · [N] pessoas

## O número que dói
Uma frase com o achado principal e o número. Exemplos: "34% das mensagens chegam fora do expediente, e quem responde é sempre a mesma pessoa." (atendimento) ou "[N] pedidos de aprovação pararam no dono; metade esperou mais de [mediana_ate_a_decisao_min] minutos pela decisão." (grupo interno). Use a mediana até a **decisão**, não até a primeira mensagem do dono: "vou ver" não destrava ninguém.

## Os ladrões, do maior para o menor
| Ladrão | Prova | Tempo estimado no período | Quem paga |
(de 3 a 6 linhas, só com prova)

## Os 3 primeiros cortes
Para cada um: o que muda, como fazer esta semana sem comprar nada, e quanto tempo deve devolver (estimativa).

## Plano de 7 dias
Dia 1 a Dia 7, uma ação por dia, a primeira em menos de 30 minutos. No dia 7, exportar de novo e rodar a mesma medida para comparar.

## Contratar ou não (só se a pessoa perguntou)
Corte primeiro, meça de novo em 2 semanas. Se depois dos cortes ainda faltar braço, a vaga é para o trabalho que sobrou, e o relatório diz qual é.

## O que esta análise não sabe
Limites honestos: amostra, suposição de minutos, conversa que acontece fora do WhatsApp.
```

Grave o relatório como `o-que-rouba-o-dia.md` na mesma pasta da conversa e mostre o resumo (o número que dói e os 3 cortes) na resposta. Avise que o `medida.json` tem trechos de conversa e não deve ser compartilhado, nem anonimizado: o que se mostra para a equipe é o relatório.

## Regras

- O vilão é o processo, nunca a pessoa. Não escreva "fulano é lento" nem sugira demissão. Se o dado mostrar uma pessoa sobrecarregada, diga que ela está sobrecarregada e por quê.
- Não invente número, porcentagem nem economia em dinheiro. Dinheiro só se o dono informar o custo da hora, e aí a conta aparece aberta.
- Cada corte precisa ser possível com o que a empresa já tem (WhatsApp Business, mensagem pronta, etiqueta, planilha, lista fixa). Ferramenta paga só como opção, depois.
- Conversa de cliente é dado pessoal. Não copie a conversa inteira para o relatório, não mande para fora e lembre a pessoa de apagar a cópia exportada quando terminar.

## Referências

- `references/cortes-comuns.md`: cortes que costumam funcionar para cada tipo de ladrão, com o primeiro passo de cada um. Leia antes de escrever a seção "Os 3 primeiros cortes".
