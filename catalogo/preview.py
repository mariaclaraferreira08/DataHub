"""
Leitura segura de arquivos para a pré-visualização de datasets.

O arquivo é lido em streaming a partir do storage do Django: apenas uma
amostra inicial é carregada para detectar codificação e delimitador, e as
linhas seguintes são percorridas uma a uma, sem carregar o arquivo inteiro
na memória.
"""

import codecs
import csv
import io


# Formatos com pré-visualização implementada e a extensão exigida para cada um.
FORMATOS_COM_PREVIEW = {
    "CSV": ".csv",
    "TSV": ".tsv",
}

LINHAS_PREVIEW = 5
TAMANHO_AMOSTRA = 64 * 1024
LIMITE_CONTAGEM_LINHAS = 200_000
LIMITE_CARACTERES_CELULA = 80
LIMITE_CARACTERES_TITULO = 500

DELIMITADORES = {
    ",": "Vírgula (,)",
    ";": "Ponto e vírgula (;)",
    "\t": "Tabulação",
    "|": "Barra vertical (|)",
}


class ErroPreview(Exception):
    """Falha que impede a montagem da pré-visualização."""


def suporta_preview(dataset):
    """Indica se o dataset tem arquivo e formato com pré-visualização."""
    if not dataset.arquivo:
        return False

    extensao = FORMATOS_COM_PREVIEW.get(dataset.formato)

    return bool(extensao) and dataset.arquivo.name.lower().endswith(extensao)


def _detectar_codificacao(amostra):
    if amostra.startswith(codecs.BOM_UTF8):
        return "utf-8-sig", "UTF-8 com BOM"

    if amostra.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return "utf-16", "UTF-16"

    try:
        # Decodificador incremental: a amostra pode terminar no meio de
        # um caractere multibyte sem que isso seja um erro.
        codecs.getincrementaldecoder("utf-8")().decode(amostra, final=False)
        return "utf-8", "UTF-8"
    except UnicodeDecodeError:
        return "cp1252", "Windows-1252 (Latin-1)"


def _detectar_delimitador(texto_amostra):
    # Descarta a última linha, que pode ter sido cortada pela amostra.
    if "\n" in texto_amostra:
        texto_amostra = texto_amostra[: texto_amostra.rfind("\n")]

    try:
        return csv.Sniffer().sniff(
            texto_amostra,
            delimiters="".join(DELIMITADORES),
        ).delimiter
    except csv.Error:
        primeira_linha = texto_amostra.split("\n", 1)[0]
        candidatos = {d: primeira_linha.count(d) for d in DELIMITADORES}
        delimitador = max(candidatos, key=candidatos.get)

        return delimitador if candidatos[delimitador] else ","


def _linha_vazia(registro):
    return not any(valor.strip() for valor in registro)


def _parece_numero(valor):
    try:
        float(valor.replace(",", "."))
        return True
    except ValueError:
        return False


def _celula(valor):
    if valor is None or not valor.strip():
        return {"ausente": True}

    return {
        "ausente": False,
        "texto": valor,
        "truncado": len(valor) > LIMITE_CARACTERES_CELULA,
        "titulo": valor[:LIMITE_CARACTERES_TITULO],
    }


def ler_preview_tabular(arquivo, formato):
    """
    Lê o cabeçalho, as primeiras linhas e a contagem de registros de um
    arquivo CSV/TSV.

    ``arquivo`` é o FieldFile do dataset; o caminho nunca vem do usuário.
    """
    try:
        bruto = arquivo.open("rb")
    except (FileNotFoundError, OSError) as erro:
        raise ErroPreview(
            "O arquivo associado a este dataset não foi encontrado "
            "no armazenamento."
        ) from erro

    with bruto:
        amostra = bruto.read(TAMANHO_AMOSTRA)

        if not amostra.strip():
            return {"vazio": True}

        codificacao, nome_codificacao = _detectar_codificacao(amostra)

        if formato == "TSV":
            delimitador = "\t"
        else:
            texto_amostra = amostra.decode(codificacao, errors="replace")
            delimitador = _detectar_delimitador(texto_amostra)

        bruto.seek(0)
        texto = io.TextIOWrapper(
            bruto,
            encoding=codificacao,
            errors="replace",
            newline="",
        )

        leitor = csv.reader(texto, delimiter=delimitador, strict=True)

        cabecalho = None
        linhas = []
        total_linhas = 0
        linhas_irregulares = 0
        contagem_completa = True
        aviso = None

        try:
            for registro in leitor:
                if _linha_vazia(registro):
                    continue

                if cabecalho is None:
                    cabecalho = registro
                    continue

                total_linhas += 1

                if len(registro) != len(cabecalho):
                    linhas_irregulares += 1

                if len(linhas) < LINHAS_PREVIEW:
                    linhas.append(registro)

                if total_linhas >= LIMITE_CONTAGEM_LINHAS:
                    contagem_completa = False
                    break

        except csv.Error as erro:
            if cabecalho is None:
                raise ErroPreview(
                    "Não foi possível interpretar o arquivo como "
                    f"{formato}. Verifique se ele está bem formatado "
                    f"(linha {leitor.line_num}: {erro})."
                ) from erro

            contagem_completa = False
            aviso = (
                f"O arquivo apresenta um erro de formatação na linha "
                f"{leitor.line_num}. A leitura foi interrompida nesse ponto."
            )

        texto.detach()

    if cabecalho is None:
        return {"vazio": True}

    # Cabeçalho composto apenas por números indica que a primeira linha
    # já são dados: ela volta para a tabela e as colunas são nomeadas.
    sem_cabecalho = all(
        _parece_numero(valor) for valor in cabecalho if valor.strip()
    ) and any(valor.strip() for valor in cabecalho)

    if sem_cabecalho:
        linhas = [cabecalho, *linhas][:LINHAS_PREVIEW]
        total_linhas += 1
        cabecalho = []

    quantidade_colunas = max(
        [len(cabecalho), *(len(linha) for linha in linhas)]
    )

    colunas = [
        (
            cabecalho[indice].strip()
            if indice < len(cabecalho) and cabecalho[indice].strip()
            else f"Coluna {indice + 1}"
        )
        for indice in range(quantidade_colunas)
    ]

    linhas_formatadas = [
        [
            _celula(linha[indice] if indice < len(linha) else None)
            for indice in range(quantidade_colunas)
        ]
        for linha in linhas
    ]

    return {
        "vazio": False,
        "colunas": colunas,
        "linhas": linhas_formatadas,
        "quantidade_colunas": quantidade_colunas,
        "total_linhas": total_linhas,
        "contagem_completa": contagem_completa,
        "linhas_irregulares": linhas_irregulares,
        "sem_cabecalho": sem_cabecalho,
        "delimitador": DELIMITADORES.get(delimitador, delimitador),
        "codificacao": nome_codificacao,
        "aviso": aviso,
    }
