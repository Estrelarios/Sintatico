"""
Gerador de Código de Três Endereços (TAC) a partir da AST.

Como utilizar: python gerador_tac.py [arquivo.esp] [saida.txt]

"""
import os
import sys

from anSintatico import analisador_sintatico
from anAST import (construir_ast, Declaracao, Atribuicao, Se, Dum, Al, Eniro, Elijero,
                   BinOp, UnOp, Literal, Var)
from anSemantico import AnalisadorSemantico
from tabelaSimbolos import TabelaSimbolos

from main import imprimir_front

# conversap de operadores da Esperanta que mudam no TAC 
OPERADORES_TAC = {"e": "&&", "au": "||", "ne": "!"}

ARITMETICOS = ("+", "-", "*", "/")
RELACIONAIS = ("==", "!=", ">", "<")

# nomes que a VM interpreta como constantes, e não como variáveis
NOMES_DA_VM = ("true", "false", "VERDADEIRO", "FALSO")

class GeradorTAC:
    
    # Percorre a AST acumulando as instruções TAC.

    def __init__(self):
        self.instrucoes = []
        self.temporarios = 0
        self.rotulos = 0
        self.tabela = TabelaSimbolos()      # refaz os escopos para saber o tipo de cada variável
        self.enderecos = {}                 # símbolo -> nome da variável no TAC

    # ---------- utilidades ----------

    def novaLinha(self, instrucao):
        self.instrucoes.append(instrucao)

    def novoTemporario(self):
        self.temporarios += 1
        return f"t{self.temporarios}"

    def novoRotulo(self):
        self.rotulos += 1
        return f"L{self.rotulos}"

    def novaLinhaRotulo(self, rotulo):
        self.novaLinha(f"{rotulo}:")

    def converter(self, endereco, origem, destino):
        """Adiciona inttofloat quando um tuta é usado onde se espera um reala."""
        if origem == "tuta" and destino == "reala":
            temp = self.novoTemporario()
            self.novaLinha(f"{temp} = inttofloat({endereco})")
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
            self.novaLinha(f"read {self.variavel(c.nome)[0]}")

        elif isinstance(c, Elijero):
            self.novaLinha(f"print {self.variavel(c.nome)[0]}")

        else:
            raise ValueError(f"comando não suportado: {type(c).__name__}")

    def declaracao(self, d):
        # o valor inicial é calculado antes de declarar: nele o nome ainda se refere ao escopo externo
        valor = self.expressao(d.init) if d.init is not None else None

        endereco = self.declarar(d.nome, d.tipo, d.linha)

        # declaração sem valor não gera instrução
        if valor is not None:
            self.novaLinha(f"{endereco} = {self.converter(valor[0], valor[1], d.tipo)}")

    def atribuicao(self, a):
        valor, tipoValor = self.expressao(a.expr)
        endereco, tipoDestino = self.variavel(a.nome)

        self.novaLinha(f"{endereco} = {self.converter(valor, tipoValor, tipoDestino)}")

    def desviarSeFalso(self, cond, rotulo):
        """Adiciona o salto para o rótulo quando a condição for falsa."""

        # comparação vai direto no desvio: ifFalse x relop y goto L
        if isinstance(cond, BinOp) and cond.op in RELACIONAIS:
            esq, direita, _ = self.operandos(cond)
            self.novaLinha(f"ifFalse {esq} {cond.op} {direita} goto {rotulo}")

        # demais condições (variável, constante, e, au, ne): ifFalse x goto L
        else:
            valor, _ = self.expressao(cond)
            self.novaLinha(f"ifFalse {valor} goto {rotulo}")

    def se(self, c):
        # sem "se ne": o desvio vai direto para o fim
        if c.senao is None:
            fim = self.novoRotulo()

            self.desviarSeFalso(c.cond, fim)
            self.bloco(c.bloco)
            self.novaLinhaRotulo(fim)
            return

        senao = self.novoRotulo()
        fim = self.novoRotulo()

        self.desviarSeFalso(c.cond, senao)
        self.bloco(c.bloco)
        self.novaLinha(f"goto {fim}")          # pula o "se ne"

        self.novaLinhaRotulo(senao)
        self.bloco(c.senao)
        self.novaLinhaRotulo(fim)

    def dum(self, c):
        inicio = self.novoRotulo()
        fim = self.novoRotulo()

        # a condição é reavaliada a cada volta, por isso fica depois do rótulo
        self.novaLinhaRotulo(inicio)
        self.desviarSeFalso(c.cond, fim)
        self.bloco(c.bloco)
        self.novaLinha(f"goto {inicio}")
        self.novaLinhaRotulo(fim)

    def al(self, c):
        # ordem: init; teste; corpo; atualização; volta ao teste
        self.tabela.entrar_escopo()          # escopo da variável do init

        self.comando(c.init)

        inicio = self.novoRotulo()
        fim = self.novoRotulo()

        self.novaLinhaRotulo(inicio)
        self.desviarSeFalso(c.cond, fim)
        self.bloco(c.bloco)
        self.atribuicao(c.atualiza)
        self.novaLinha(f"goto {inicio}")
        self.novaLinhaRotulo(fim)

        self.tabela.sair_escopo()

    # ---------- expressões: devolvem (endereço, tipo) ----------

    def expressao(self, noExpr):
        """Adiciona as instruções necessárias para calcular a expressão e diz onde o resultado está."""

        # constante: é usada diretamente, sem temporário
        if isinstance(noExpr, Literal):
            return literalTac(noExpr), noExpr.tipo

        if isinstance(noExpr, Var):
            return self.variavel(noExpr.nome)

        # operador unário: t = op y
        if isinstance(noExpr, UnOp):
            valor, tipo = self.expressao(noExpr.operando)
            temp = self.novoTemporario()
            self.novaLinha(f"{temp} = {OPERADORES_TAC.get(noExpr.op, noExpr.op)}{valor}")
            return temp, tipo

        # operador binário: t = y op z
        if isinstance(noExpr, BinOp):
            esq, direita, tipoOperandos = self.operandos(noExpr)
            temp = self.novoTemporario()
            self.novaLinha(f"{temp} = {esq} {OPERADORES_TAC.get(noExpr.op, noExpr.op)} {direita}")

            # aritmético mantém o tipo dos operandos; relacional e lógico resultam em bolea
            return temp, tipoOperandos if noExpr.op in ARITMETICOS else "bolea"

        raise ValueError(f"expressão não suportada: {type(noExpr).__name__}")

    def operandos(self, noExpr):
        """Calcula os dois lados e converte para o mesmo tipo. Devolve (esq, dir, tipo)."""
        esq, tipoEsq = self.expressao(noExpr.esq)
        direita, tipoDir = self.expressao(noExpr.dir)

        # basta um lado reala para a operação ser feita em reala
        tipo = "reala" if "reala" in (tipoEsq, tipoDir) else tipoEsq

        return self.converter(esq, tipoEsq, tipo), self.converter(direita, tipoDir, tipo), tipo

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


def literalTac(literal):
    """Escreve uma constante da Esperanta no formato do TAC."""
    if literal.tipo == "bolea":
        return "true" if literal.valor == "vere" else "false"

    # caractere: a VM só reconhece texto entre aspas duplas
    if literal.tipo == "karaktero":
        return f'"{literal.valor[1:-1]}"'

    return literal.valor        # números não mudam


def gerarArquivo(caminho, saida):
    """Roda o front end e, se não houver erros, gera, imprime e salva o TAC."""
    raiz, errosLex, errosSint, avisosPanico = analisador_sintatico(caminho)
    imprimir_front(errosLex, errosSint, avisosPanico)

    if errosLex or errosSint:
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

    gerarArquivo(args[0] if args else "teste_valido.esp",
                  args[1] if len(args) > 1 else "output/codigo_tac.txt")
