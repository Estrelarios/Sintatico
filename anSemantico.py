"""

Percorre a AST (anAST) com uma TabelaSimbolos e verifica as regras:

  1 - declaração antes do uso e redeclaração no mesmo escopo
  2 - compatibilidade de tipos em declaração/atribuição
  3 - tipos dos operandos de operadores aritméticos, relacionais e lógicos
  4 - condições de se/dum/al devem ser bolea (if, else, for)
  5 - eniro/elijero exigem variável declarada

Avisos (não impedem a compilação): variável usada sem inicialização, variável nunca usada.


"""
from anAST import (Declaracao, Atribuicao, Se, Dum, Al, Eniro, Elijero,
                   BinOp, UnOp, Literal, Var)
from tabelaSimbolos import TabelaSimbolos

NUMERICOS = ("tuta", "reala")
ERRO = "erro"   # tipo especial: já houve erro na subexpressão, evita erros em cascata


class AnalisadorSemantico:
    def __init__(self):
        self.tabela = TabelaSimbolos()
        self.erros = []

    # ---------- utilidades ----------

    def erro(self, linha, msg):
        # acumula o erro e a análise continua
        self.erros.append(f"Linha {linha}: {msg}")

    def compativel(self, destino, origem):
        """Atribuição origem -> destino."""
        # tipos iguais, ou inteiro promovido para real
        return destino == origem or (destino == "reala" and origem == "tuta")

    # ---------- comandos ----------

    def analisar(self, programa):
        """Ponto de entrada: devolve True se não houver erros semânticos."""
        # escopo principal (bloco do precipa)
        self.tabela.entrar_escopo()
        self.comandos(programa.comandos)
        self.tabela.sair_escopo()

        return not self.erros

    def comandos(self, comandos):
        for c in comandos:
            self.comando(c)

    def bloco(self, bloco):
        # cada bloco tem o seu próprio escopo
        self.tabela.entrar_escopo()
        self.comandos(bloco.comandos)
        self.tabela.sair_escopo()

    def comando(self, c):
        # escolhe a verificação pelo tipo do nó da AST

        if isinstance(c, Declaracao):
            self.declaracao(c)

        elif isinstance(c, Atribuicao):
            self.atribuicao(c)

        elif isinstance(c, Se):
            self.condicao(c.cond, "se")
            self.bloco(c.bloco)

            if c.senao:
                self.bloco(c.senao)

        elif isinstance(c, Dum):
            self.condicao(c.cond, "dum")
            self.bloco(c.bloco)

        elif isinstance(c, Al):
            self.tabela.entrar_escopo()          # escopo da variável do init

            self.comando(c.init)
            self.condicao(c.cond, "al")
            self.atribuicao(c.atualiza)
            self.bloco(c.bloco)

            self.tabela.sair_escopo()

        elif isinstance(c, (Eniro, Elijero)):
            # entrada e saída só exigem que a variável exista
            self.usar(c.nome, c.linha)

    def declaracao(self, d):
        # verifica se foi declarado com o tipo correto
        tipo_init = self.tipo(d.init) if d.init is not None else None

        # regra 1 o nome não pode se repetir no mesmo escopo (redeclaração)
        if self.tabela.declarar(d.nome, d.tipo, d.linha) is None:
            ant = self.tabela.buscar(d.nome)
            self.erro(d.linha, f"variável '{d.nome}' já declarada neste escopo (linha {ant.linha})")
            return

        # regra 2 o valor inicial precisa ser compatível com o tipo declarado
        if tipo_init is not None and tipo_init != ERRO and not self.compativel(d.tipo, tipo_init):
            self.erro(d.linha, f"não é possível inicializar '{d.nome}' ({d.tipo}) com valor {tipo_init}")

    def atribuicao(self, elemento):
        tipo_expr = self.tipo(elemento.expr)

        # regra 1 a variável precisa ter sido declarada antes de usar
        simbolo = self.usar(elemento.nome, elemento.linha)
        if simbolo is None:
            return

        # regra 2 o valor precisa ser compatível com o tipo da variável
        if tipo_expr != ERRO and not self.compativel(simbolo.tipo, tipo_expr):
            self.erro(elemento.linha, f"não é possível atribuir {tipo_expr} a '{elemento.nome}' ({simbolo.tipo})")

    def condicao(self, expr, nome):
        # regra 4 condições de se, dum e al devem ser booleanas
        tipo = self.tipo(expr)

        if tipo not in (ERRO, "bolea"):
            self.erro(expr.linha, f"condição de '{nome}' deve ser bolea, encontrado {tipo}")

    def usar(self, nome, linha):
        # regra 1declaração antes do uso: devolve o Simbolo, ou None se não existir
        simbolo = self.tabela.buscar(nome)

        if simbolo is None:
            self.erro(linha, f"variável '{nome}' não declarada")

        return simbolo

    # ---------- expressões: devolvem o tipo (ou ERRO) ----------

    def tipo(self, tipo_no):
        # constante: o tipo já vem definido na AST
        if isinstance(tipo_no, Literal):
            return tipo_no.tipo

        # variável: o tipo vem da tabela de símbolos
        if isinstance(tipo_no, Var):
            simbolo = self.usar(tipo_no.nome, tipo_no.linha)
            return simbolo.tipo if simbolo else ERRO

        # operador unário
        if isinstance(tipo_no, UnOp):
            tipo = self.tipo(tipo_no.operando)
            if tipo == ERRO:
                return ERRO

            if tipo_no.op == "-":
                if tipo in NUMERICOS:
                    return tipo
                self.erro(tipo_no.linha, f"operador '-' unário exige tuta ou reala, encontrado {tipo}")

            else:  # ne
                if tipo == "bolea":
                    return "bolea"
                self.erro(tipo_no.linha, f"operador 'ne' exige bolea, encontrado {tipo}")

            return ERRO

        # operador binário
        if isinstance(tipo_no, BinOp):
            return self.binop(tipo_no)

        return ERRO

    def binop(self, tipo_no):
        # primeiro resolve os dois lados
        te, td = self.tipo(tipo_no.esq), self.tipo(tipo_no.dir)
        if ERRO in (te, td):
            return ERRO

        op = tipo_no.op

        # aritméticos: só números; basta um real para o resultado ser real
        if op in ("+", "-", "*", "/"):
            if te in NUMERICOS and td in NUMERICOS:
                return "reala" if "reala" in (te, td) else "tuta"

            self.erro(tipo_no.linha, f"operador '{op}' exige operandos numéricos, encontrado {te} e {td}")
            return ERRO

        # lógicos: só booleanos
        if op in ("e", "au"):
            if te == td == "bolea":
                return "bolea"

            self.erro(tipo_no.linha, f"operador '{op}' exige operandos bolea, encontrado {te} e {td}")
            return ERRO

        # relacionais
        if op in ("==", "!="):
            # igualdade: dois números ou dois valores do mesmo tipo
            ok = (te in NUMERICOS and td in NUMERICOS) or te == td

        else:  # > <
            # ordem: dois números ou dois caracteres
            ok = (te in NUMERICOS and td in NUMERICOS) or te == td == "karaktero"

        if ok:
            return "bolea"

        self.erro(tipo_no.linha, f"operador '{op}' não se aplica a {te} e {td}")
        return ERRO
