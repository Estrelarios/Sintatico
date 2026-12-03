from dataclasses import dataclass
from typing import List, Optional, Union

# Aqui cada dataclass representa um tipo de nó da AST

# nós que podem aparecer onde se espera uma expressão
    # (entre aspas porque as classes são definidas mais abaixo)
Expressao = Union["BinOp", "UnOp", "Literal", "Var"] # cuidar com "expressao" da gramatica 

# nós que representam um comando
Comando = Union["Declaracao", "Atribuicao", "Se", "Dum", "Al", "Eniro", "Elijero"]


# ---------- nós da estrutura do programa ----------

# raiz da árvore: precipa() { ... }
@dataclass  # dataclass evita ter q ficar criando init pra tudo, tipo uma struct do C pra usar com classe pelo q entendi
class Programa:
    comandos: List[Comando]
    linha: int = 0


# trecho entre chaves -> abre um escopo próprio
@dataclass
class Bloco:
    comandos: List[Comando]
    linha: int = 0


# ---------- nós de comandos ----------

# tuta x = 0;  
# ou 
# tuta = x (init é None quando não há valor inicial)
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


# se (cond) { } se ne { }  (senao vira None quando não é declarado)
# if / if else
@dataclass
class Se:
    cond: Expressao
    bloco: Bloco
    senao: Optional[Bloco]
    linha: int = 0


# dum (cond) { }
# while
@dataclass
class Dum:
    cond: Expressao
    bloco: Bloco
    linha: int = 0


# al (init; cond; atualiza) { }
# for
@dataclass
class Al:
    init: Union["Declaracao", "Atribuicao"]
    cond: Expressao
    atualiza: "Atribuicao"
    bloco: Bloco
    linha: int = 0


# eniro(x);  entrada
# scanf
@dataclass
class Eniro:
    nome: str
    linha: int = 0


# elijero(x);  saída
# printf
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
    """ Devolve o primeiro filho direto do nó que tenha o simbolo buscado"""

    for filho in no.filhos: # passa por todos os filhos ate achar
        if filho.simbolo == simbolo:
            return filho

    raise KeyError(simbolo)


def linha_de(no):
    """ 
    Descobre a linha do código-fonte onde começa um nó da árvore de derivação;
    Serve pro semântico saber onde apontar os erros
    
    """

    # se o nó é folha ja tem o tokenes
    if no.token is not None:
        return no.token.linha

    # nó interno: procura nos filhos, da esquerda para a direita
    for filho in no.filhos:
        
        linha = linha_de(filho)
        if linha: 
            return linha

    # produção vazia (ε): não tem token
    return 0


# ---------- conversão: programa e comandos ----------

def construir_ast(raiz):
    # init da estrutura, cria e retorna a raiz
    return programa(raiz)


def programa(no):
    # simbolo inicial da gramatica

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
    """ BLOCO -> { LISTACOMANDOS } """

    return Bloco(lista(filho_de(no, "LISTACOMANDOS")), linha_de(no))


def comando(no):
    # tendi nao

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

    id_token = filho_de(no, "id").token
    return Declaracao(tipo(no), id_token.lexema, init, id_token.linha)


def atribuicao(no):
    # também usada para ALATUALIZA (iterador do i no for), que tem a mesma forma sem o ';'
    id_token = filho_de(no, "id").token
    return Atribuicao(id_token.lexema, expressao(filho_de(no, "EXPRESSAO")), id_token.linha)


def se(no):
    # o "se ne" é opcional: COM_SENE sem filhos é a produção vazia
    sene = filho_de(no, "COM_SENE")
    senao = bloco(filho_de(sene, "BLOCO")) if sene.filhos else None

    return Se(expressao(filho_de(no, "EXPRESSAO")), bloco(filho_de(no, "BLOCO")), senao, linha_de(no))


def dum(no):
    return Dum(expressao(filho_de(no, "EXPRESSAO")), bloco(filho_de(no, "BLOCO")), linha_de(no))


def alinit(no):
    #  init do for

    id_token = filho_de(no, "id").token
    expr = expressao(filho_de(no, "EXPRESSAO"))

    # com TIPO o init declara uma variável; sem TIPO apenas atribui
    if any(f.simbolo == "TIPO" for f in no.filhos):
        return Declaracao(tipo(no), id_token.lexema, expr, id_token.linha)

    return Atribuicao(id_token.lexema, expr, id_token.linha)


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
    """Manda processar respeitando a prioridade EXPRESSAO > LOGICA > RELACIONAL > ARITMETICA > TERMO > FATOR."""
    simbolo = no.simbolo

    if simbolo == "EXPRESSAO":
        return expressao(no.filhos[0])

    # nível lógico: e, au
    if simbolo == "EXPRESSAOLOGICA":
        return cadeia(no.filhos[0], no.filhos[1], expressao)

    # nível relacional: no máximo um operador (não encadeia)
    if simbolo == "EXPRESSAORELACIONAL":
        esq = expressao(no.filhos[0])
        linha = no.filhos[1]

        if not linha.filhos:
            return esq

        op = linha.filhos[0].filhos[0].token
        return BinOp(op.lexema, esq, expressao(linha.filhos[1]), op.linha)

    # nível aditivo: +, -
    if simbolo == "EXPRESSAOARITMETICA":
        return cadeia(no.filhos[0], no.filhos[1], expressao)

    # nível multiplicativo: *, /
    if simbolo == "TERMO":
        return cadeia(no.filhos[0], no.filhos[1], expressao)

    if simbolo == "FATOR":
        return fator(no)

    raise ValueError(simbolo)


def cadeia(primeiro, resto, conv):
    """ Monta uma sequencia de operações de mesma precedencia, LL(1) nao permite recursao a esquerda entao assim funciona """
    esq = conv(primeiro)

    while resto.filhos:
        op_no, operando, resto = resto.filhos

        # o operador é um terminal direto ou está dentro de OPLOGICO
        op = op_no.token if op_no.token is not None else op_no.filhos[0].token

        # o que foi montado até aqui vira o lado esquerdo do novo nó
        esq = BinOp(op.lexema, esq, conv(operando), op.linha)

    return esq


def fator(no):
    """
    FATOR -> '-' FATOR | 'ne' FATOR | '(' EXPRESSAO ')'
       | <id> | <num_int> | <num_real> | <caractere> | 'vere' | 'malvere'
    
    """
    filhos = no.filhos

    # um único filho: variável ou literal
    if len(filhos) == 1:
        token = filhos[0].token

        if token.tipo == "id":
            return Var(token.lexema, token.linha)

        if token.tipo in TIPO_LITERAL:
            return Literal(TIPO_LITERAL[token.tipo], token.lexema, token.linha)

        return Literal("bolea", token.lexema, token.linha)   # vere / malvere

    # '(' EXPRESSAO ')': os parênteses não viram nó
    if filhos[0].simbolo == "(":
        return expressao(filhos[1])

    # '-' FATOR  |  'ne' FATOR
    return UnOp(filhos[0].token.lexema, fator(filhos[1]), filhos[0].token.linha)


# ---------- impressão (--ast) ----------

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