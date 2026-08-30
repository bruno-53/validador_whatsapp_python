"""
VALIDADOR WHATSAPP
Verifica, pelo WhatsApp Web, se uma lista de telefones tem conta no WhatsApp.

Uso:
    python main.py --ddi 55 --entrada numeros.txt --saida resultado.csv

Antes de valer a lista inteira, calibre o detector com dois numeros que voce
ja conhece (um COM WhatsApp e um SEM):

    python main.py --calibrar-sim 5511999999999 --calibrar-nao 5511000000000

Sem calibragem o script recusa a rodar. O motivo esta em DETECCAO, abaixo.
"""

import argparse
import csv
import os
import random
import sys
import time
import unicodedata

from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.firefox import GeckoDriverManager

# ---------------------------------------------------------------- DETECCAO
#
# A versao anterior decidia por 'try: acha o erro / except: e valido'. Um
# seletor desatualizado cai no except, entao TODO numero virava POSITIVO --
# o script falhava aprovando, sem avisar. Como o WhatsApp Web muda de DOM com
# frequencia, essa e a falha mais provavel, nao a mais rara.
#
# Aqui cada numero termina em um de tres estados, nunca em dois:
#
#   TEM           caixa de mensagem abriu
#   NAO_TEM       dialogo de numero invalido apareceu
#   INDETERMINADO nenhum dos dois em ATE segundos -> nao afirmamos nada
#
# INDETERMINADO e um resultado legitimo, nao um erro a esconder. Se ele
# dominar a saida, os seletores envelheceram: conserte-os antes de confiar
# na lista. E para isso que serve --calibrar-sim/--calibrar-nao.

URL = "https://web.whatsapp.com/send?phone={}&text&type=phone_number&app_absent=1"

# Caixa de composicao: sinal de que a conversa abriu, logo o numero existe.
SEL_CAIXA = (By.CSS_SELECTOR, 'div[contenteditable="true"][data-tab]')

# Dialogo de erro. Casamos por texto (varios idiomas) porque a estrutura muda
# mais que as frases.
SEL_DIALOGO = (By.CSS_SELECTOR, '[role="dialog"], [data-testid="popup-contents"]')
FRASES_INVALIDO = (
    "url e invalido",             # pt: "telefone compartilhado por url e invalido"
    "link e invalido",            # pt (variante)
    "shared via url is invalid",  # en
    "url no es valido",           # es
    "url non e valido",           # it
    "url est invalide",           # fr
)

# QR na tela = sessao deslogada. Sem isso o script rotularia a lista inteira.
SEL_QR = (By.CSS_SELECTOR, 'canvas[aria-label], div[data-ref]')


def _normaliza(texto):
    """minusculas sem acento, para casar frase em qualquer idioma/acentuacao."""
    plano = unicodedata.normalize("NFKD", texto or "")
    plano = "".join(c for c in plano if not unicodedata.combining(c))
    return plano.lower()


def checar(navegador, numero, ate):
    """Retorna 'TEM', 'NAO_TEM' ou 'INDETERMINADO' para um numero ja com DDI."""
    navegador.get(URL.format(numero))
    limite = time.time() + ate

    while time.time() < limite:
        # Deslogou no meio da lista: aborta em vez de rotular errado.
        if navegador.find_elements(*SEL_QR):
            raise RuntimeError("sessao caiu (QR na tela) -- rode de novo e releia o QR")

        for dialogo in navegador.find_elements(*SEL_DIALOGO):
            texto = _normaliza(dialogo.text)
            if any(f in texto for f in FRASES_INVALIDO):
                return "NAO_TEM"

        if navegador.find_elements(*SEL_CAIXA):
            return "TEM"

        time.sleep(0.4)

    return "INDETERMINADO"


def calibrar(navegador, sim, nao, ate):
    """Prova que o detector separa os dois casos antes de valer a lista."""
    print("\n--- CALIBRAGEM ---")
    r_sim = checar(navegador, sim, ate)
    print(f"  numero COM WhatsApp ({sim}): detectado {r_sim}")
    r_nao = checar(navegador, nao, ate)
    print(f"  numero SEM WhatsApp ({nao}): detectado {r_nao}")

    if r_sim == "TEM" and r_nao == "NAO_TEM":
        print("  OK: o detector distingue os dois casos.\n")
        return True

    print(
        "\n  FALHOU. Os seletores nao correspondem mais ao WhatsApp Web atual.\n"
        "  Nao rode a lista assim: o resultado nao significaria nada.\n"
        "  Ajuste SEL_CAIXA / SEL_DIALOGO / FRASES_INVALIDO no topo do arquivo.\n",
        file=sys.stderr,
    )
    return False


def ler_numeros(caminho, ddi):
    """Le o arquivo, prefixa o DDI quando faltar, remove repetidos e lixo."""
    if not os.path.exists(caminho):
        sys.exit(f"arquivo nao encontrado: {caminho}")

    vistos, numeros = set(), []
    with open(caminho, encoding="utf-8") as f:
        for linha in f:
            so_digitos = "".join(c for c in linha if c.isdigit())
            if not so_digitos:
                continue
            completo = so_digitos if so_digitos.startswith(ddi) else ddi + so_digitos
            if completo not in vistos:
                vistos.add(completo)
                numeros.append(completo)
    return numeros


def ja_processados(caminho):
    """Permite retomar de onde parou em vez de refazer a lista inteira."""
    if not os.path.exists(caminho):
        return set()
    with open(caminho, encoding="utf-8", newline="") as f:
        return {l["numero"] for l in csv.DictReader(f) if l.get("numero")}


def main():
    p = argparse.ArgumentParser(description="Valida se numeros tem WhatsApp.")
    p.add_argument("--ddi", default="55", help="codigo do pais (padrao 55)")
    p.add_argument("--entrada", default="numeros.txt")
    p.add_argument("--saida", default="resultado.csv")
    p.add_argument("--ate", type=float, default=25.0, help="segundos por numero")
    p.add_argument("--pausa-min", type=float, default=8.0)
    p.add_argument("--pausa-max", type=float, default=20.0)
    p.add_argument("--calibrar-sim", help="numero que VOCE sabe que tem WhatsApp")
    p.add_argument("--calibrar-nao", help="numero que VOCE sabe que nao tem")
    p.add_argument(
        "--sem-calibrar",
        action="store_true",
        help="pula a calibragem (nao recomendado: pode gerar lista sem sentido)",
    )
    args = p.parse_args()

    if not args.sem_calibrar and not (args.calibrar_sim and args.calibrar_nao):
        sys.exit(
            "Informe --calibrar-sim e --calibrar-nao (um numero que tem WhatsApp e um\n"
            "que nao tem). Sem isso nao da para saber se a deteccao ainda funciona.\n"
            "Para assumir o risco mesmo assim, use --sem-calibrar."
        )

    numeros = ler_numeros(args.entrada, args.ddi)
    feitos = ja_processados(args.saida)
    fila = [n for n in numeros if n not in feitos]
    if feitos:
        print(f"{len(feitos)} ja processados, retomando os {len(fila)} restantes.")
    if not fila:
        sys.exit("nada a fazer.")

    print(
        "\nATENCAO: consultar muitos numeros desconhecidos em sequencia e o padrao\n"
        "que o antiabuso do WhatsApp procura. Use um numero descartavel, nunca o\n"
        "numero principal do seu negocio.\n"
    )

    navegador = webdriver.Firefox(service=Service(GeckoDriverManager().install()))
    contagem = {"TEM": 0, "NAO_TEM": 0, "INDETERMINADO": 0}

    try:
        navegador.get("https://web.whatsapp.com/")
        print("Leia o QR no navegador e tecle ENTER aqui.")
        input("...")

        WebDriverWait(navegador, 60).until_not(
            EC.presence_of_element_located(SEL_QR)
        )

        if not args.sem_calibrar:
            if not calibrar(navegador, args.calibrar_sim, args.calibrar_nao, args.ate):
                sys.exit(2)

        novo = not os.path.exists(args.saida)
        with open(args.saida, "a", encoding="utf-8", newline="") as f:
            escritor = csv.writer(f)
            if novo:
                escritor.writerow(["numero", "status"])

            for i, numero in enumerate(fila, 1):
                try:
                    status = checar(navegador, numero, args.ate)
                except WebDriverException as e:
                    status = "INDETERMINADO"
                    print(f"  ({type(e).__name__} em {numero})", file=sys.stderr)

                contagem[status] += 1
                escritor.writerow([numero, status])
                f.flush()  # grava na hora: uma queda no meio nao perde o feito
                print(f"[{i}/{len(fila)}] {numero}: {status}")

                if i < len(fila):
                    time.sleep(random.uniform(args.pausa_min, args.pausa_max))

    except (KeyboardInterrupt, RuntimeError) as e:
        if isinstance(e, RuntimeError):
            print(f"\n{e}", file=sys.stderr)
        print("\ninterrompido -- o que ja foi checado esta salvo.", file=sys.stderr)
    finally:
        navegador.quit()

    total = sum(contagem.values())
    print(f"\n--- RESULTADO ({total} checados) ---")
    for chave in ("TEM", "NAO_TEM", "INDETERMINADO"):
        print(f"{chave:<14} {contagem[chave]}")
    print(f"salvo em {args.saida}")

    if contagem["INDETERMINADO"] > total * 0.2:
        print(
            "\nMais de 20% indeterminados: provavelmente os seletores envelheceram.\n"
            "Trate esses numeros como NAO VERIFICADOS, nao como validos.",
            file=sys.stderr,
        )


if __name__ == "__main__":
    main()
