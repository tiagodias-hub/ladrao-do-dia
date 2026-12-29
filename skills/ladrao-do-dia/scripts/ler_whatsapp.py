#!/usr/bin/env python3
"""Lê uma conversa exportada do WhatsApp (.txt) e mede o que rouba o dia.

Uso:
  python3 ler_whatsapp.py conversa.txt [--anonimizar] [--equipe "Ana,Bruno"]
                          [--min-msg 0.5] [--min-audio 1.5] [--inicio 8] [--fim 18]
                          [--saida resultado.json]

Só biblioteca padrão. Não usa rede, não envia nada para lugar nenhum.
Aceita o formato do Android e do iPhone, em português e em inglês.
Telefones e e-mails dos exemplos saem sempre mascarados.
"""
import argparse
import json
import re
import statistics
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime

# 12/03/2026 09:15 - Nome: texto   |   [12/03/2026, 09:15:22] Nome: texto   |   3/12/26, 9:15 AM - Nome: texto
CABECALHO = [
    re.compile(r"^\u200e?\[(?P<d>\d{1,2}/\d{1,2}/\d{2,4}),? (?P<h>\d{1,2}:\d{2}(?::\d{2})?(?:\s?[APap]\.?[Mm]\.?)?)\] (?P<resto>.*)$"),
    re.compile(r"^\u200e?(?P<d>\d{1,2}/\d{1,2}/\d{2,4}),? (?P<h>\d{1,2}:\d{2}(?::\d{2})?(?:\s?[APap]\.?[Mm]\.?)?) - (?P<resto>.*)$"),
]
MIDIA_AUDIO = re.compile(r"(audio omitted|áudio ocultado|audio ocultado|\.opus|ptt-|<áudio|mensagem de voz)", re.I)
MIDIA_OUTRA = re.compile(r"(<m[íi]dia oculta>|<media omitted>|imagem ocultada|image omitted|v[íi]deo ocultado|video omitted|"
                         r"documento ocultado|document omitted|figurinha omitida|sticker omitted|\(arquivo anexado\)|\(file attached\))", re.I)
APAGADA = re.compile(r"(mensagem apagada|mensagem foi apagada|this message was deleted|you deleted this message)", re.I)
SAUDACAO = re.compile(r"(tudo bem|tudo bom|td bem|como vai|beleza)\s*\?", re.I)
TRATAMENTO = re.compile(r"\b((?i:dona|seu|sr\.?|sra\.?|dr\.?|dra\.?|cliente|da|do|de|pra|pro|com))\s+(?!Pessoa\b)([A-ZÁÉÍÓÚÂÊÔÃÕÇ][a-záéíóúâêôãõç]{2,})")
FERIADOS = {(1, 1): "Confraternização", (21, 4): "Tiradentes", (1, 5): "Dia do Trabalho", (7, 9): "Independência",
            (12, 10): "N. Sra. Aparecida", (2, 11): "Finados", (15, 11): "Proclamação da República",
            (20, 11): "Consciência Negra", (25, 12): "Natal"}
TELEFONE = re.compile(r"(\+?\(?\d[\d\s().-]{7,}\d)")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")

STOP = set("""a o e é de da do das dos em no na nos nas um uma uns umas para pra pro por com sem que se me te
lhe eu tu ele ela nos vos eles elas meu minha seu sua isso isto esse essa este esta aquele aquela ai aí
la lá ja já so só tb tbm vc voce você vcs ok blz beleza oi ola olá bom dia boa tarde noite obrigado obrigada
the a an of to in is it and or for on you i we""".split())

CATEGORIAS = {
    "cobrança de status (cadê, já foi, previsão)": r"\b(cad[eê]|j[aá] foi|j[aá] saiu|j[aá] chegou|chegou|previs[aã]o|status|andamento|quando fica|quando sai|quando chega|ficou pronto|t[aá] pronto)\b",
    "preço e orçamento": r"\b(quanto|valor|pre[cç]o|or[cç]amento|desconto|custa|tabela)\b",
    "pedido de arquivo ou documento": r"\b(manda|envia|me passa|pdf|nota|nf|boleto|comprovante|pix|planilha|contrato|foto)\b",
    "pedido de aprovação (só perguntas)": r"\b(posso|pode (dar|passar|fazer|mandar|liberar|fechar)|aprova|autoriza|libera|confirma)\b",
    "retrabalho e erro": r"\b(errad[oa]|refaz|refazer|corrig|faltou|esqueceu|esqueci|n[aã]o era isso|trocad[oa]|voltar l[aá])\b",
    "endereço, horário e agenda": r"\b(endere[cç]o|hor[aá]rio|que horas|agenda|amanh[aã]|visita|reuni[aã]o|onde fica|localiza)\b",
}


def sem_acento(t):
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def mascara(t):
    t = EMAIL.sub("[e-mail]", t)
    return TELEFONE.sub(lambda m: "[telefone]" if sum(c.isdigit() for c in m.group(1)) >= 8 else m.group(1), t)


def ler_data(d, h):
    h = h.replace(".", "").upper().replace("\u202f", " ")
    d1, d2, ano = d.split("/")
    ano = int(ano) + (2000 if len(ano) == 2 else 0)
    ampm = "AM" in h or "PM" in h
    # Formato americano (mês/dia) costuma vir com AM/PM; o brasileiro é dia/mês.
    dia, mes = (int(d2), int(d1)) if ampm else (int(d1), int(d2))
    if mes > 12:
        dia, mes = mes, dia
    hh = re.match(r"(\d{1,2}):(\d{2})(?::(\d{2}))?", h)
    hora, minuto, seg = int(hh.group(1)), int(hh.group(2)), int(hh.group(3) or 0)
    if ampm:
        hora = hora % 12 + (12 if "PM" in h else 0)
    return datetime(ano, mes, dia, hora, minuto, seg)


def ler(caminho):
    texto = open(caminho, encoding="utf-8-sig", errors="replace").read()
    msgs, atual = [], None
    for linha in texto.splitlines():
        linha = linha.replace("\u200e", "").replace("\u202f", " ")
        m = None
        for rx in CABECALHO:
            m = rx.match(linha)
            if m:
                break
        if m:
            resto = m.group("resto")
            if ": " not in resto:  # aviso do sistema (entrou, criou o grupo, criptografia)
                atual = None
                continue
            autor, msg = resto.split(": ", 1)
            try:
                quando = ler_data(m.group("d"), m.group("h"))
            except ValueError:
                atual = None
                continue
            atual = {"quando": quando, "autor": autor.strip(), "texto": msg}
            msgs.append(atual)
        elif atual is not None:
            atual["texto"] += "\n" + linha
    return msgs


def eh_pergunta(t):
    return "?" in SAUDACAO.sub(" ", t)


def normaliza(t):
    t = sem_acento(t)
    t = re.sub(r"https?://\S+", " ", t)
    t = re.sub(r"\d+", " ", t)
    palavras = [p for p in re.findall(r"[a-z]+", t) if p not in STOP and len(p) > 2]
    return palavras


def agrupar(itens, limiar=0.6):
    """Agrupa textos parecidos (palavras em comum). Guloso e simples, serve para conversa de empresa."""
    grupos = []
    for texto, autor in itens:
        chave = set(normaliza(texto))
        if len(chave) < 2:
            continue
        for g in grupos:
            inter = len(chave & g["chave"])
            uniao = len(chave | g["chave"]) or 1
            if inter / uniao >= limiar:
                g["n"] += 1
                g["autores"].add(autor)
                if len(g["exemplos"]) < 3 and texto not in g["exemplos"]:
                    g["exemplos"].append(texto)
                break
        else:
            grupos.append({"chave": chave, "n": 1, "autores": {autor}, "exemplos": [texto]})
    grupos.sort(key=lambda g: -g["n"])
    return grupos


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("arquivo")
    ap.add_argument("--anonimizar", action="store_true", help="troca nomes por Pessoa A, Pessoa B...")
    ap.add_argument("--equipe", default="", help="nomes da equipe separados por vírgula (o resto conta como cliente)")
    ap.add_argument("--min-msg", type=float, default=0.5, help="SUPOSIÇÃO: minutos para ler e responder 1 mensagem")
    ap.add_argument("--min-audio", type=float, default=1.5, help="SUPOSIÇÃO: minutos para ouvir e responder 1 áudio")
    ap.add_argument("--inicio", type=int, default=8, help="hora que o expediente começa")
    ap.add_argument("--fim", type=int, default=18, help="hora que o expediente termina")
    ap.add_argument("--sabado-ate", type=int, default=0, help="hora que fecha no sábado (0 = não abre sábado)")
    ap.add_argument("--dono", default="", help="nome do dono como aparece no WhatsApp (mede a espera pela resposta dele)")
    ap.add_argument("--saida", default="", help="grava o JSON neste arquivo")
    a = ap.parse_args()

    msgs = ler(a.arquivo)
    if not msgs:
        sys.exit("Não achei mensagens. Confira se é o .txt exportado pelo WhatsApp (Exportar conversa > Sem mídia).")

    autores = [x for x, _ in Counter(m["autor"] for m in msgs).most_common()]
    apelido = {n: (f"Pessoa {chr(65 + i)}" if i < 26 else f"Pessoa {i + 1}") for i, n in enumerate(autores)} if a.anonimizar else {n: n for n in autores}
    equipe = {e.strip() for e in a.equipe.split(",") if e.strip()}
    legenda = {v: k for k, v in apelido.items()} if a.anonimizar else {}

    def limpa(t):
        """Mascara telefone e e-mail sempre; com --anonimizar troca também nomes dentro do texto."""
        t = mascara(t)
        if a.anonimizar:
            for nome, ap_ in sorted(apelido.items(), key=lambda kv: -len(kv[0])):
                for parte in sorted({nome, nome.split()[0]}, key=len, reverse=True):
                    if len(parte) >= 3:
                        t = re.sub(r"\b" + re.escape(parte) + r"\b", ap_, t)
            t = TRATAMENTO.sub(lambda m: m.group(1) + " [cliente]", t)
        return t

    for m in msgs:
        t = m["texto"]
        m["tipo"] = "audio" if MIDIA_AUDIO.search(t) else "midia" if MIDIA_OUTRA.search(t) else "apagada" if APAGADA.search(t) else "texto"

    ini, fim = msgs[0]["quando"], msgs[-1]["quando"]
    dias_ativos = len({m["quando"].date() for m in msgs})
    por_hora = Counter(m["quando"].hour for m in msgs)
    por_dia_semana = Counter(["seg", "ter", "qua", "qui", "sex", "sáb", "dom"][m["quando"].weekday()] for m in msgs)
    def fora_do_horario(q):
        if q.weekday() == 6 or (q.day, q.month) in FERIADOS:
            return True
        if q.weekday() == 5:
            return not a.sabado_ate or q.hour < a.inicio or q.hour >= a.sabado_ate
        return q.hour < a.inicio or q.hour >= a.fim

    fora = [m for m in msgs if fora_do_horario(m["quando"])]
    feriados = Counter(FERIADOS[(m["quando"].day, m["quando"].month)] + f" ({m['quando']:%d/%m})" for m in msgs if (m["quando"].day, m["quando"].month) in FERIADOS)
    fora_ids = {id(m) for m in fora}

    pessoa = defaultdict(lambda: {"mensagens": 0, "audios": 0, "midias": 0, "caracteres": 0, "fora_do_expediente": 0})
    for m in msgs:
        p = pessoa[apelido[m["autor"]]]
        p["mensagens"] += 1
        p["audios"] += m["tipo"] == "audio"
        p["midias"] += m["tipo"] == "midia"
        p["caracteres"] += len(m["texto"]) if m["tipo"] == "texto" else 0
        p["fora_do_expediente"] += id(m) in fora_ids

    # Tempo até alguém responder: troca de autor dentro de 12 h.
    espera = defaultdict(list)
    for ant, m in zip(msgs, msgs[1:]):
        if m["autor"] != ant["autor"]:
            minutos = (m["quando"] - ant["quando"]).total_seconds() / 60
            if 0 <= minutos <= 720:
                espera[apelido[m["autor"]]].append(minutos)
    resposta = {k: {"respostas": len(v), "mediana_min": round(statistics.median(v), 1), "acima_de_1h": sum(x > 60 for x in v)}
                for k, v in espera.items()}

    # Espera pelo dono: pergunta de outra pessoa até a próxima mensagem do dono.
    espera_dono = None
    if a.dono:
        if a.dono not in apelido:
            sys.exit(f"--dono '{a.dono}' não aparece na conversa. Nomes encontrados: {', '.join(autores)}")
        rx_aprov = re.compile(CATEGORIAS["pedido de aprovação (só perguntas)"], re.I)
        rx_adia = re.compile(r"depois|agora n[aã]o|vou ver|mais tarde|amanh[aã]|ja te falo|te retorno|daqui a pouco", re.I)
        primeira, decisao, sem_resposta, adiou, msgs_adiando, total = [], [], 0, 0, 0, 0
        for i, m in enumerate(msgs):
            if m["autor"] != a.dono and m["tipo"] == "texto" and eh_pergunta(m["texto"]) and rx_aprov.search(sem_acento(m["texto"])):
                total += 1
                do_dono = [x for x in msgs[i + 1:] if x["autor"] == a.dono and (x["quando"] - m["quando"]).total_seconds() <= 86400]
                if not do_dono:
                    sem_resposta += 1
                    continue
                primeira.append((do_dono[0]["quando"] - m["quando"]).total_seconds() / 60)
                # Decisão = primeira mensagem do dono em texto que não adia (áudio e foto não contam: não dá para ler).
                dec = next((x for x in do_dono if x["tipo"] == "texto" and not rx_adia.search(sem_acento(x["texto"]))), None)
                antes = do_dono[:do_dono.index(dec)] if dec else do_dono
                msgs_adiando += sum(1 for x in antes if x["tipo"] == "texto" and rx_adia.search(sem_acento(x["texto"])))
                adiou += any(x["tipo"] == "texto" and rx_adia.search(sem_acento(x["texto"])) for x in antes)
                if dec:
                    decisao.append((dec["quando"] - m["quando"]).total_seconds() / 60)
                else:
                    sem_resposta += 1
        med = lambda v: round(statistics.median(v), 1) if v else None
        espera_dono = {"pedidos_de_aprovacao": total,
                       "mediana_ate_a_decisao_min": med(decisao), "decisao_acima_de_1h": sum(x > 60 for x in decisao),
                       "mediana_ate_a_primeira_mensagem_do_dono_min": med(primeira),
                       "pedidos_em_que_o_dono_adiou_antes": adiou, "mensagens_de_adiamento": msgs_adiando,
                       "sem_decisao_por_texto_em_24h": sem_resposta,
                       "obs": "Decisão = 1ª mensagem de texto do dono que não adia ('vou ver', 'depois'). Áudio não conta como decisão porque não dá para ler. Confira por amostra."}

    textos = [(m["texto"].strip(), apelido[m["autor"]]) for m in msgs if m["tipo"] == "texto"]
    perguntas = agrupar([(t, au) for t, au in textos if eh_pergunta(t)])
    repetidas = agrupar([(t, au) for t, au in textos if len(t) >= 25], limiar=0.75)

    categorias = {}
    for nome, rx in CATEGORIAS.items():
        r = re.compile(rx, re.I)
        achou = [(t, au) for t, au in textos if r.search(sem_acento(t)) or r.search(t)]
        if "só perguntas" in nome:
            achou = [(t, au) for t, au in achou if eh_pergunta(t)]
        categorias[nome] = {"mensagens": len(achou), "exemplos": [limpa(t)[:160] for t, _ in achou[:3]]}

    n_audio = sum(m["tipo"] == "audio" for m in msgs)
    n_midia = sum(m["tipo"] == "midia" for m in msgs)
    n_texto = len(msgs) - n_audio - n_midia
    minutos = (n_texto + n_midia) * a.min_msg + n_audio * a.min_audio
    minutos_teto = n_texto * a.min_msg + (n_audio + n_midia) * a.min_audio
    lado = {}
    if equipe or a.dono:
        for m in msgs:
            k = "dono" if m["autor"] == a.dono else "equipe" if m["autor"] in equipe else "cliente_ou_outros"
            lado[k] = lado.get(k, 0) + 1

    r = {
        "arquivo": a.arquivo.split("/")[-1],
        "periodo": {"inicio": ini.isoformat(sep=" "), "fim": fim.isoformat(sep=" "), "dias_com_mensagem": dias_ativos},
        "totais": {"mensagens": len(msgs), "audios": n_audio, "midias": sum(m["tipo"] == "midia" for m in msgs),
                   "apagadas": sum(m["tipo"] == "apagada" for m in msgs), "pessoas": len(autores),
                   "media_por_dia_ativo": round(len(msgs) / max(dias_ativos, 1), 1),
                   "obs_midia": "No Android, a exportação sem mídia marca áudio, foto e vídeo igual (<Mídia oculta>), então áudio entra em 'midias'. No iPhone o áudio vem separado."},
        "fora_do_expediente": {"mensagens": len(fora), "percentual": round(100 * len(fora) / len(msgs), 1),
                               "regra": f"seg a sex das {a.inicio}h às {a.fim}h" + (f", sábado até {a.sabado_ate}h" if a.sabado_ate else ", sábado fechado") + ", domingo e feriado nacional fora"},
        "mensagens_em_feriado_nacional": dict(feriados),
        "por_hora": {f"{h:02d}h": por_hora.get(h, 0) for h in range(24) if por_hora.get(h)},
        "hora_de_pico": f"{por_hora.most_common(1)[0][0]:02d}h",
        "dias_de_pico": [{"dia": f"{d:%d/%m/%Y}", "mensagens": n} for d, n in Counter(m["quando"].date() for m in msgs).most_common(3)],
        "por_dia_da_semana": dict(por_dia_semana),
        "por_pessoa": dict(sorted(pessoa.items(), key=lambda kv: -kv[1]["mensagens"])),
        "tempo_de_resposta": resposta,
        "espera_pelo_dono": espera_dono if a.dono else "informe --dono para medir quanto a equipe espera pela resposta do dono",
        "lado": lado or "informe --equipe e --dono para separar dono, equipe e cliente",
        "perguntas_que_se_repetem": [{"vezes": g["n"], "quem_pergunta": sorted(g["autores"]), "exemplos": [limpa(e)[:160] for e in g["exemplos"]]}
                                     for g in perguntas if g["n"] >= 2][:15],
        "textos_digitados_de_novo": [{"vezes": g["n"], "quem_escreve": sorted(g["autores"]), "exemplo": limpa(g["exemplos"][0])[:200]}
                                     for g in repetidas if g["n"] >= 3][:10],
        "categorias": categorias,
        "estimativa_de_tempo": {
            "minutos_no_periodo": round(minutos),
            "horas_no_periodo": round(minutos / 60, 1),
            "horas_por_dia_ativo": round(minutos / 60 / max(dias_ativos, 1), 2),
            "horas_se_toda_midia_for_audio": round(minutos_teto / 60, 1),
            "suposicao": f"{a.min_msg} min por mensagem de texto e {a.min_audio} min por áudio. É estimativa, não medição. Ajuste com --min-msg e --min-audio.",
            "fora_da_conta": "Só conta ler e responder. Espera parada, ida e volta por retrabalho e ligação não entram.",
        },
        "aviso": "Este arquivo tem trechos de conversa. Não compartilhe, nem anonimizado; mostre o relatório.",
    }
    saida = json.dumps(r, ensure_ascii=False, indent=1)
    if a.saida:
        open(a.saida, "w", encoding="utf-8").write(saida)
        if legenda:
            leg = re.sub(r"\.json$", "", a.saida) + ".legenda.json"
            open(leg, "w", encoding="utf-8").write(json.dumps(legenda, ensure_ascii=False, indent=1))
            print(f"legenda dos apelidos (só para o dono): {leg}")
        print(f"ok: {len(msgs)} mensagens lidas, resultado em {a.saida}")
    else:
        print(saida)


if __name__ == "__main__":
    main()
