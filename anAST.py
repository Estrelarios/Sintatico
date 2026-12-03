from dataclasses import dataclass
from typing import List, Optional, Union

# Aqui cada dataclass representa um tipo de nó da AST

# nós que podem aparecer onde se espera uma expressão
# (entre aspas porque as classes são definidas mais abaixo)
Expressao = Union["BinOp", "UnOp", "Literal", "Var"] # cuidar com "expressao" da gramatica 

# nós que representam um comando
Comando = Union["Declaracao", "Atribuicao", "Se", "Dum", "Al", "Eniro", "Elijero"]


# ---------- nós da estrutura do programa ----------

# raiz da árvore: o conteúdo de precipa() { ... }
@dataclass  # dataclass evita ter q ficar criando init pra tudo, tipo uma struct do C pra usar com classe pelo q entendi
class Programa:
    comandos: List[Comando]
    linha: int = 0


# trecho entre chaves, que abre um escopo próprio
@dataclass
class Bloco:
    comandos: List[Comando]
    linha: int = 0


# ---------- nós de comandos ----------

# tuta x = 0;  (init é None quando não há valor inicial)
@dataclass
class Declaracao:
    tipo: str
    nome: str
    init: Optional[Expressao]
    linha: int = 0


# x = expressão;
@dataclass
class Atribuicao:
    nome: str
    expr: Expressao
    linha: int = 0


# se (cond) { } se ne { }  (senao é None quando não há "se ne")
@dataclass
class Se:
    cond: Expressao
    bloco: Bloco
    senao: Optional[Bloco]
    linha: int = 0


# dum (cond) { }
@dataclass
class Dum:
    cond: Expressao
    bloco: Bloco
    linha: int = 0


# al (init; cond; atualiza) { }
@dataclass
class Al:
    init: Union["Declaracao", "Atribuicao"]
    cond: Expressao
    atualiza: "Atribuicao"
    bloco: Bloco
    linha: int = 0


# eniro(x);  entrada
@dataclass
class Eniro:
    nome: str
    linha: int = 0


# elijero(x);  saída
@dataclass
class Elijero:
    nome: str
    linha: int = 0


# ---------- nós de expressões ----------

# operador com dois operandos: + - * / == != > < e au
@dataclass
class BinOp:
    op: str
    esq: Expressao
    dir: Expressao
    linha: int = 0


# operador com um operando
@dataclass
class UnOp:
    op: str                 # '-' ou 'ne'
    operando: Expressao
    linha: int = 0


# valor constante escrito no código
@dataclass
class Literal:
    tipo: str               # tuta | reala | karaktero | bolea
    valor: str
    linha: int = 0


# uso de uma variável dentro de uma expressão
@dataclass
class Var:
    nome: str
    linha: int = 0


# ---------- conversão: funções de apoio ----------

# classe do token literal -> tipo da linguagem
TIPO_LITERAL = {"num_int": "tuta", "num_real": "reala", "caractere": "karaktero"}


def filho_de(no, simbolo):
    """Primeiro filho com o símbolo dado."""
    for filho in no.filhos:
        if filho.simbolo == simbolo:
            return filho

    raise KeyError(simbolo)


def linha_de(no):
    """Linha do primeiro token folha dentro do nó."""
    # folha: o próprio nó tem o token
    if no.token is not None:
        return no.token.linha

    # nó interno: procura nos filhos, da esquerda para a direita
    for filho in no.filhos:
        l = linha_de(filho)
        if l:
            return l

    # produção vazia (ε): não há token
    return 0


# ---------- conversão: programa e comandos ----------

def construir_ast(raiz):
    """Ponto de entrada: recebe a raiz da árvore de derivação e devolve a AST."""
    return programa(raiz)


def programa(no):
    return Programa(lista(filho_de(no, "LISTACOMANDOS")), linha_de(no))


def lista(no):
    """LISTACOMANDOS -> COMANDO LISTACOMANDOS | ε (iterativo)."""
    comandos = []

    # sem filhos significa que chegou na produção vazia
    while no.filhos:
        comandos.append(comando(no.filhos[0]))
        no = no.filhos[1]

    return comandos


def bloco(no):
    return Bloco(lista(filho_de(no, "LISTACOMANDOS")), linha_de(no))


def comando(no):
    # COMANDO tem um único filho, que diz qual é o comando
    filho = no.filhos[0]

    # escolhe a função de conversão pelo nome do não-terminal
    return {
        "DECLARACAO": declaracao,
        "ATRIBUICAO": atribuicao,
        "COM_SE": se,
        "COM_DUM": dum,
        "COM_AL": al,
        "COM_ENIRO": lambda n: Eniro(filho_de(n, "id").token.lexema, linha_de(n)),
        "COM_ELIJERO": lambda n: Elijero(filho_de(n, "id").token.lexema, linha_de(n)),
    }[filho.simbolo](filho)


def tipo(no):
    # lexema do tipo (tuta, reala, karaktero ou bolea)
    return filho_de(no, "TIPO").filhos[0].token.lexema


def declaracao(no):
    resto = filho_de(no, "RESTODECLARACAO")

    # o valor inicial é opcional: só existe se houver '=' EXPRESSAO
    init = expressao(filho_de(resto, "EXPRESSAO")) if any(f.simbolo == "EXPRESSAO" for f in resto.filhos) else None

    id_tok = filho_de(no, "id").token
    return Declaracao(tipo(no), id_tok.lexema, init, id_tok.linha)


def atribuicao(no):
    # também usada para ALATUALIZA, que tem a mesma forma sem o ';'
    id_tok = filho_de(no, "id").token
    return Atribuicao(id_tok.lexema, expressao(filho_de(no, "EXPRESSAO")), id_tok.linha)


def se(no):
    # o "se ne" é opcional: COM_SENE sem filhos é a produção vazia
    sene = filho_de(no, "COM_SENE")
    senao = bloco(filho_de(sene, "BLOCO")) if sene.filhos else None

    return Se(expressao(filho_de(no, "EXPRESSAO")), bloco(filho_de(no, "BLOCO")), senao, linha_de(no))


def dum(no):
    return Dum(expressao(filho_de(no, "EXPRESSAO")), bloco(filho_de(no, "BLOCO")), linha_de(no))


def alinit(no):
    id_tok = filho_de(no, "id").token
    expr = expressao(filho_de(no, "EXPRESSAO"))

    # com TIPO o init declara uma variável; sem TIPO apenas atribui
    if any(f.simbolo == "TIPO" for f in no.filhos):
        return Declaracao(tipo(no), id_tok.lexema, expr, id_tok.linha)

    return Atribuicao(id_tok.lexema, expr, id_tok.linha)


def al(no):
    # filhos: al ( ALINIT ; EXPRESSAO ; ALATUALIZA ) BLOCO
    return Al(
        alinit(filho_de(no, "ALINIT")),
        expressao(filho_de(no, "EXPRESSAO")),
        atribuicao(filho_de(no, "ALATUALIZA")),
        bloco(filho_de(no, "BLOCO")),
        linha_de(no),
    )


# ---------- conversão: expressões ----------

def expressao(no):
    """Despacha pelos níveis EXPRESSAO > LOGICA > RELACIONAL > ARITMETICA > TERMO > FATOR."""
    s = no.simbolo

    if s == "EXPRESSAO":
        return expressao(no.filhos[0])

    # nível lógico: e, au
    if s == "EXPRESSAOLOGICA":
        return cadeia(no.filhos[0], no.filhos[1], expressao)

    # nível relacional: no máximo um operador (não encadeia)
    if s == "EXPRESSAORELACIONAL":
        esq = expressao(no.filhos[0])
        linha = no.filhos[1]

        if not linha.filhos:
            return esq

        op = linha.filhos[0].filhos[0].token
        return BinOp(op.lexema, esq, expressao(linha.filhos[1]), op.linha)

    # nível aditivo: +, -
    if s == "EXPRESSAOARITMETICA":
        return cadeia(no.filhos[0], no.filhos[1], expressao)

    # nível multiplicativo: *, /
    if s == "TERMO":
        return cadeia(no.filhos[0], no.filhos[1], expressao)

    if s == "FATOR":
        return fator(no)

    raise ValueError(s)


def cadeia(primeiro, resto, conv):
    """Dobra à esquerda: X -> A X' ; X' -> op A X' | ε  (associatividade à esquerda)."""
    esq = conv(primeiro)

    while resto.filhos:
        op_no, operando, resto = resto.filhos

        # o operador é um terminal direto ou está dentro de OPLOGICO
        op = op_no.token if op_no.token is not None else op_no.filhos[0].token

        # o que foi montado até aqui vira o lado esquerdo do novo nó
        esq = BinOp(op.lexema, esq, conv(operando), op.linha)

    return esq


def fator(no):
    f = no.filhos

    # um único filho: variável ou literal
    if len(f) == 1:
        t = f[0].token

        if t.tipo == "id":
            return Var(t.lexema, t.linha)

        if t.tipo in TIPO_LITERAL:
            return Literal(TIPO_LITERAL[t.tipo], t.lexema, t.linha)

        return Literal("bolea", t.lexema, t.linha)   # vere / malvere

    # '(' EXPRESSAO ')': os parênteses não viram nó
    if f[0].simbolo == "(":
        return expressao(f[1])

    # '-' FATOR  |  'ne' FATOR
    return UnOp(f[0].token.lexema, fator(f[1]), f[0].token.linha)


# ---------- impressão (depuração) ----------

def imprimir_ast(n, recuo=0):
    pad = "  " * recuo

    # lista de comandos: imprime um por um no mesmo nível
    if isinstance(n, list):
        for x in n:
            imprimir_ast(x, recuo)

    # nó da AST
    elif hasattr(n, "__dataclass_fields__"):
        # campos simples (textos) aparecem na mesma linha do nome do nó
        simples = {k: v for k, v in vars(n).items()
                   if k != "linha" and not (isinstance(v, list) or hasattr(v, "__dataclass_fields__"))}
        print(f"{pad}{type(n).__name__} {simples if simples else ''}")

        # campos que são nós ou listas são impressos abaixo, com mais recuo
        for k, v in vars(n).items():
            if isinstance(v, list) or hasattr(v, "__dataclass_fields__"):
                print(f"{pad}  .{k}:")
                imprimir_ast(v, recuo + 2)
