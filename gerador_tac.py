"""
Gerador de Código de Três Endereços (TAC) a partir da AST.

Uso: python gerador_tac.py [arquivo.esp] [saida.txt]

Segue a notação do material da disciplina. O que o material não cobre segue o que a Berti VM aceita:

  eniro(x)        -> read x
  elijero(x)      -> print x
  vere / malvere  -> true / false
  'c'             -> "c"
  e / au / ne     -> && / || / !

Regra de conversão adotada: a única conversão da linguagem é tuta -> reala (inttofloat).
"""
import os
import sys

from anSintatico import analisador_sintatico
from anAST import (construir_ast, Declaracao, Atribuicao, Se, Dum, Al, Eniro, Elijero,
                   BinOp, UnOp, Literal, Var)
from anSemantico import AnalisadorSemantico
from tabelaSimbolos import TabelaSimbolos
from main import imprimir_front

# operadores da Esperanta que mudam de escrita no TAC (os demais são iguais)
OPERADORES_TAC = {"e": "&&", "au": "||", "ne": "!"}

ARITMETICOS = ("+", "-", "*", "/")
RELACIONAIS = ("==", "!=", ">", "<")

# nomes que a VM interpreta como constantes, e não como variáveis
NOMES_DA_VM = ("true", "false", "VERDADEIRO", "FALSO")


class GeradorTAC:
    """
    Percorre a AST e acumula as instruções TAC.

    Espera um programa que já passou pela análise semântica, por isso não verifica erros.
    """

    def __init__(self):
        self.instrucoes = []
        self.temporarios = 0
        self.rotulos = 0
        self.tabela = TabelaSimbolos()      # refaz os escopos para saber o tipo de cada variável
        self.enderecos = {}                 # símbolo -> nome da variável no TAC

    # ---------- utilidades ----------

    def emitir(self, instrucao):
        self.instrucoes.append(instrucao)

    def novo_temporario(self):
        self.temporarios += 1
        return f"t{self.temporarios}"

    def novo_rotulo(self):
        self.rotulos += 1
        return f"L{self.rotulos}"

    def emitir_rotulo(self, rotulo):
        self.emitir(f"{rotulo}:")

    def converter(self, endereco, origem, destino):
        """Emite inttofloat quando um tuta é usado onde se espera um reala."""
        if origem == "tuta" and destino == "reala":
            temp = self.novo_temporario()
            self.emitir(f"{temp} = inttofloat({endereco})")
            return temp

        return endereco

    # ---------- variáveis ----------

    def declarar(self, nome, tipo, linha):
        """
        Registra a variável e devolve o nome que ela terá no TAC.

        O TAC não tem escopos, então alguns nomes ganham um sufixo. O ponto não é aceito
        nos identificadores da Esperanta, logo o nome novo nunca colide com um do programa.
        """
        endereco = nome

        # esconde uma variável de um bloco externo: sem o sufixo, sobrescreveria o valor dela
        if self.tabela.buscar(nome) is not None:
            endereco = f"{nome}.{self.tabela.nivel + 1}"

        # nome igual ao de um temporário (t1, t2...) ou ao de uma constante da VM
        elif (nome[0] == "t" and nome[1:].isdigit()) or nome in NOMES_DA_VM:
            endereco = f"{nome}.v"

        simbolo = self.tabela.declarar(nome, tipo, linha)
        self.enderecos[id(simbolo)] = endereco      # id() diferencia símbolos de mesmo nome

        return endereco

    def variavel(self, nome):
        """Devolve (nome no TAC, tipo) da variável visível no escopo atual."""
        simbolo = self.tabela.buscar(nome)

        return self.enderecos[id(simbolo)], simbolo.tipo

    # ---------- programa e comandos ----------

    def gerar(self, programa):
        """Recebe a AST e devolve a lista de instruções TAC."""
        # escopo principal (bloco do precipa)
        self.tabela.entrar_escopo()
        self.comandos(programa.comandos)
        self.tabela.sair_escopo()

        return self.instrucoes

    def comandos(self, comandos):
        for c in comandos:
            self.comando(c)

    def bloco(self, bloco):
        # mesmo controle de escopo do semântico
        self.tabela.entrar_escopo()
        self.comandos(bloco.comandos)
        self.tabela.sair_escopo()

    def comando(self, c):
        # escolhe a geração pelo tipo do nó da AST

        if isinstance(c, Declaracao):
            self.declaracao(c)

        elif isinstance(c, Atribuicao):
            self.atribuicao(c)

        elif isinstance(c, Se):
            self.se(c)

        elif isinstance(c, Dum):
            self.dum(c)

        elif isinstance(c, Al):
            self.al(c)

        elif isinstance(c, Eniro):
            self.emitir(f"read {self.variavel(c.nome)[0]}")

        elif isinstance(c, Elijero):
            self.emitir(f"print {self.variavel(c.nome)[0]}")

        else:
            raise ValueError(f"comando não suportado: {type(c).__name__}")

    def declaracao(self, d):
        # o valor inicial é calculado antes de declarar: nele o nome ainda se refere ao escopo externo
        valor = self.expressao(d.init) if d.init is not None else None

        endereco = self.declarar(d.nome, d.tipo, d.linha)

        # declaração sem valor não gera instrução
        if valor is not None:
            self.emitir(f"{endereco} = {self.converter(valor[0], valor[1], d.tipo)}")

    def atribuicao(self, a):
        valor, tipo_valor = self.expressao(a.expr)
        endereco, tipo_destino = self.variavel(a.nome)

        self.emitir(f"{endereco} = {self.converter(valor, tipo_valor, tipo_destino)}")

    def desviar_se_falso(self, cond, rotulo):
        """Emite o salto para o rótulo quando a condição for falsa."""

        # comparação vai direto no desvio: ifFalse x relop y goto L
        if isinstance(cond, BinOp) and cond.op in RELACIONAIS:
            esq, direita, _ = self.operandos(cond)
            self.emitir(f"ifFalse {esq} {cond.op} {direita} goto {rotulo}")

        # demais condições (variável, constante, e, au, ne): ifFalse x goto L
        else:
            valor, _ = self.expressao(cond)
            self.emitir(f"ifFalse {valor} goto {rotulo}")

    def se(self, c):
        # sem "se ne": o desvio vai direto para o fim
        if c.senao is None:
            fim = self.novo_rotulo()

            self.desviar_se_falso(c.cond, fim)
            self.bloco(c.bloco)
            self.emitir_rotulo(fim)
            return

        senao = self.novo_rotulo()
        fim = self.novo_rotulo()

        self.desviar_se_falso(c.cond, senao)
        self.bloco(c.bloco)
        self.emitir(f"goto {fim}")          # pula o "se ne"

        self.emitir_rotulo(senao)
        self.bloco(c.senao)
        self.emitir_rotulo(fim)

    def dum(self, c):
        inicio = self.novo_rotulo()
        fim = self.novo_rotulo()

        # a condição é reavaliada a cada volta, por isso fica depois do rótulo
        self.emitir_rotulo(inicio)
        self.desviar_se_falso(c.cond, fim)
        self.bloco(c.bloco)
        self.emitir(f"goto {inicio}")
        self.emitir_rotulo(fim)

    def al(self, c):
        # ordem: init; teste; corpo; atualização; volta ao teste
        self.tabela.entrar_escopo()          # escopo da variável do init

        self.comando(c.init)

        inicio = self.novo_rotulo()
        fim = self.novo_rotulo()

        self.emitir_rotulo(inicio)
        self.desviar_se_falso(c.cond, fim)
        self.bloco(c.bloco)
        self.atribuicao(c.atualiza)
        self.emitir(f"goto {inicio}")
        self.emitir_rotulo(fim)

        self.tabela.sair_escopo()

    # ---------- expressões: devolvem (endereço, tipo) ----------

    def expressao(self, no_expr):
        """Emite o necessário para calcular a expressão e diz onde o resultado está."""

        # constante: é usada diretamente, sem temporário
        if isinstance(no_expr, Literal):
            return literal_tac(no_expr), no_expr.tipo

        if isinstance(no_expr, Var):
            return self.variavel(no_expr.nome)

        # operador unário: t = op y
        if isinstance(no_expr, UnOp):
            valor, tipo = self.expressao(no_expr.operando)
            temp = self.novo_temporario()
            self.emitir(f"{temp} = {OPERADORES_TAC.get(no_expr.op, no_expr.op)}{valor}")
            return temp, tipo

        # operador binário: t = y op z
        if isinstance(no_expr, BinOp):
            esq, direita, tipo_operandos = self.operandos(no_expr)
            temp = self.novo_temporario()
            self.emitir(f"{temp} = {esq} {OPERADORES_TAC.get(no_expr.op, no_expr.op)} {direita}")

            # aritmético mantém o tipo dos operandos; relacional e lógico resultam em bolea
            return temp, tipo_operandos if no_expr.op in ARITMETICOS else "bolea"

        raise ValueError(f"expressão não suportada: {type(no_expr).__name__}")

    def operandos(self, no_expr):
        """Calcula os dois lados e converte para o mesmo tipo. Devolve (esq, dir, tipo)."""
        esq, tipo_esq = self.expressao(no_expr.esq)
        direita, tipo_dir = self.expressao(no_expr.dir)

        # basta um lado reala para a operação ser feita em reala
        tipo = "reala" if "reala" in (tipo_esq, tipo_dir) else tipo_esq

        return self.converter(esq, tipo_esq, tipo), self.converter(direita, tipo_dir, tipo), tipo

    # ---------- saída ----------

    def imprimir(self):
        print("\nCódigo de três endereços:")

        for instrucao in self.instrucoes:
            # rótulos ficam na margem, instruções recuadas
            print(instrucao if instrucao.endswith(":") else f"    {instrucao}")

    def salvar(self, caminho):
        """Grava o TAC em um arquivo, para ser colado ou carregado na VM."""
        pasta = os.path.dirname(caminho)

        if pasta:
            os.makedirs(pasta, exist_ok=True)

        with open(caminho, "w", encoding="utf-8") as arquivo:
            arquivo.write("".join(f"{instrucao}\n" for instrucao in self.instrucoes))


def literal_tac(literal):
    """Escreve uma constante da Esperanta no formato do TAC."""
    if literal.tipo == "bolea":
        return "true" if literal.valor == "vere" else "false"

    # caractere: a VM só reconhece texto entre aspas duplas
    if literal.tipo == "karaktero":
        return f'"{literal.valor[1:-1]}"'

    return literal.valor        # números não mudam


def gerar_arquivo(caminho, saida):
    """Roda o front end e, se não houver erros, gera, imprime e salva o TAC."""
    raiz, erros_lex, erros_sint, avisos_panico = analisador_sintatico(caminho)
    imprimir_front(erros_lex, erros_sint, avisos_panico)

    if erros_lex or erros_sint:
        print("\nTAC não gerado: corrija os erros léxicos/sintáticos.")
        return False

    ast = construir_ast(raiz)
    semantico = AnalisadorSemantico()

    if not semantico.analisar(ast):
        print(f"\nFALHA: {len(semantico.erros)} erro(s) semântico(s):")
        for erro in semantico.erros:
            print("  -", erro)

        print("\nTAC não gerado: corrija os erros semânticos.")
        return False

    gerador = GeradorTAC()
    gerador.gerar(ast)
    gerador.imprimir()
    gerador.salvar(saida)

    print(f"\nTAC salvo em {saida}")
    return True


if __name__ == "__main__":
    args = sys.argv[1:]

    gerar_arquivo(args[0] if args else "teste_valido.esp",
                  args[1] if len(args) > 1 else "output/codigo_tac.txt")
