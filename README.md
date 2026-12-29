# Ladrão do Dia

> Antes de cortar alguém da folha, corte o que rouba o dia dessa pessoa.

Skill grátis para **Claude Code**, app do **Claude** e outros agentes compatíveis com Agent Skills (Codex, Cursor, Gemini CLI e outros que leem `SKILL.md`).

## O que ela faz

1. Lê o .txt exportado do WhatsApp (grupo da equipe ou atendimento), no Android ou no iPhone.
2. Mede volume, hora e dia de pico, mensagens fora do expediente e em feriado, tempo de resposta.
3. Mede quanto a equipe espera o dono decidir ("posso?", "pode dar?") até a decisão de verdade.
4. Agrupa as perguntas que se repetem e os textos digitados de novo.
5. Entrega o relatório "O que rouba o dia" com os 3 primeiros cortes e um plano de 7 dias.

## Instalar

**Com um comando** (precisa de Node.js):

```bash
npx skills add tiagodias-hub/ladrao-do-dia
```

Para instalar para o seu usuário em todos os projetos, some `-g`. Para escolher o agente, `-a claude-code`.

**Sem Node.js** (Claude Code): copie a pasta `skills/ladrao-do-dia` para `~/.claude/skills/ladrao-do-dia`.

**No app do Claude**: baixe o `.zip` da pasta `skills/ladrao-do-dia` e envie na área de Skills das configurações (Capacidades). A execução de código precisa estar ligada.

Precisa de Python 3 no computador. Nenhuma biblioteca extra.

## Como usar

1. No WhatsApp, abra a conversa > Mais > **Exportar conversa** > **Sem mídia**. Salve o .txt numa pasta.
2. Abra o Claude Code nessa pasta (ou mande o arquivo no app do Claude).
3. Peça: *"Acha o que rouba o dia da minha equipe nessa conversa. Eu sou o [seu nome], a equipe é [nomes]. Expediente 8h às 18h."*
4. Receba o `o-que-rouba-o-dia.md` na mesma pasta. Para mostrar para a equipe, peça para trocar os nomes.

Frase que já ativa a skill: *"Exportei o grupo da minha equipe do WhatsApp. Acha o que tá roubando o dia da galera."*

## Privacidade e limites

O script roda no seu computador e não usa internet. Para escrever o resultado, o agente (Claude ou outro) lê o arquivo e os trechos que precisa, como lê qualquer arquivo que você mostra para ele: use com a mesma regra de privacidade que você já usa com a sua IA.

O script roda no seu computador, só com Python, sem internet. Telefone e e-mail saem mascarados. Com a opção de trocar nomes, os nomes da equipe e de clientes viram "Pessoa A", "[cliente]". O `medida.json` tem trechos da conversa: não compartilhe; mostre o relatório. Apague a exportação quando terminar.

## Exemplo

Veja exemplo/ (conversa fictícia de uma vidraçaria inventada e o relatório gerado). Tudo ali é inventado para teste.

## Estrutura

```
skills/ladrao-do-dia/
  SKILL.md        instruções que o agente segue
  scripts/        conta e leitura em Python puro (sem internet)
  references/     material de apoio que o agente lê quando precisa
```

## Quem fez

Tiago Dias · TWB. 9 anos programando, 3 anos especializado em IA. Trabalho do Brasil para 3 empresas americanas usando IA.
Siga [@twbtiago](https://www.instagram.com/twbtiago/) no Instagram.

Licença MIT. Use, adapte e distribua. Sem garantia: confira o resultado antes de tomar decisão.
