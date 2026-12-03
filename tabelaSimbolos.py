"""Tabela de símbolos com escopos aninhados (pilha de dicionários)."""
from dataclasses import dataclass


# informações guardadas sobre cada variável declarada
@dataclass # dataclass evita ter q ficar criando init pra tudo, tipo uma struct do C pra usar com classe pelo q entendi
class Simbolo:
    nome: str
    tipo: str
    linha: int
    escopo: int                 # nível de aninhamento (0 = bloco de precipa)


class TabelaSimbolos:
    def __init__(self):
        self.escopos = []       # pilha de {nome: Simbolo}
        self.historico = []     # todos os símbolos já declarados, na ordem (para relatório)

    # ---------- escopos ----------

    @property # deixa vc usar self.nivel em vez de self.nivel()
    def nivel(self):
        # profundidade do escopo atual
        # 0 == global
        return len(self.escopos) - 1

    def entrar_escopo(self):
        # inicialia um escopo novo (dicionário vazio no topo da pilha)

        self.escopos.append({})

    def sair_escopo(self):
        """Deleta o escopo atual, descartando seus símbolos."""

        self.escopos.pop()

    # ---------- inserção e acesso ----------

    def declarar(self, nome, tipo, linha):
        """Retorna o Simbolo criado, ou None se já existe no escopo atual."""

        # a redeclaração é verificada só no escopo do topo
        if nome in self.escopos[-1]:
            return None

        simbolo = Simbolo(nome, tipo, linha, self.nivel)

        self.escopos[-1][nome] = simbolo
        self.historico.append(simbolo)

        return simbolo

    def buscar(self, nome):
        """Procura do escopo mais interno para o mais externo."""

        for escopo in reversed(self.escopos):
            if nome in escopo:
                return escopo[nome]

        # não encontrado em nenhum escopo aberto
        return None

    # ---------- relatório ----------

    def imprimir(self):

        # printa a tabela de simbolos no final da execução do  semantico
        print("\nTabela de símbolos:")
        print(f"  {'nome':<12}{'tipo':<12}{'linha':<7}escopo")

        for simbolo in self.historico:
            print(f"  {simbolo.nome:<12}{simbolo.tipo:<12}{simbolo.linha:<7}{simbolo.escopo}")
