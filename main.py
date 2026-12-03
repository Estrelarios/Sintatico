"""
Uso: python main.py [arquivo.esp] [saida.txt] [--ast]
"""
import sys

from anSintatico import analisador_sintatico
from anAST import construir_ast, imprimir_ast
from anSemantico import AnalisadorSemantico
from gerador_tac import GeradorTAC


def imprimir_front(erros_lex, erros_sint, avisos_panico):
    """ Printa os resultados das análises léxica e sintática."""


    # erros léxicos
    if erros_lex:
        print("Erros Léxicos:")
        for err in erros_lex:
            print(f"  Linha {err.linha}: {err.erro}")

    # recuperações feitas pelo sintático (modo pânico)
    for aviso in avisos_panico:
        print(aviso)

    # resultado da analise
    if not erros_sint:
        print("\nSUCESSO: Nenhum erro sintático encontrado!")

    else:
        print(f"\nFALHA: {len(erros_sint)} erro(s) sintático(s):")
        for err in erros_sint:
            print("  -", err)


def analisar_arquivo(caminho, mostrar_ast=False, saida="output/codigo_tac.txt"):
    """Invoca as etapas de análise, gera o TAC e apresenta os resultados. Devolve True se não houve erros."""
    

    # 1. análises léxica e sintática (o sintático chama o léxico via tokenizar() )
    raiz, erros_lex, erros_sint, avisos_panico = analisador_sintatico(caminho)

    # 1.1 imprime os erros se houver
    imprimir_front(erros_lex, erros_sint, avisos_panico)

    # se tem erros erros a árvore fica incompleta, então para 
    if erros_lex or erros_sint:
        print("\nAnálise semântica não executada: corrija os erros léxicos/sintáticos.")
        return False

    # 2. constrói a AST
    ast = construir_ast(raiz)

    # mostrar ast é um argumento opcional, --ast
    if mostrar_ast:
        print("\nAST:")
        imprimir_ast(ast)

    # 3. análise semântica
    semantico = AnalisadorSemantico()
    ok = semantico.analisar(ast) 

    # 4. resultados
    semantico.tabela.imprimir() # imprime o historico da tabela de simbolos

    if ok:
        print("\nSUCESSO: Nenhum erro semântico encontrado!")

        # 5. geração do código de três endereços (só chega aqui sem nenhum erro)
        gerador = GeradorTAC()
        gerador.gerar(ast)
        gerador.imprimir()
        gerador.salvar(saida)
        print(f"\nTAC salvo em {saida}")

    else:
        print(f"\nFALHA: {len(semantico.erros)} erro(s) semântico(s):")
        for e in semantico.erros:
            print("  -", e)

    return ok # retorna o resultado de toda a analise


if __name__ == "__main__":
    # separa o caminho do arquivo das opções (começadas por --)
    args = [a for a in sys.argv[1:] if not a.startswith("--")]

    # sem argumento usa o teste válido; adicionar --ast para mostrar a AST
    analisar_arquivo(args[0] if args else "teste_valido.esp", "--ast" in sys.argv,
                     args[1] if len(args) > 1 else "output/codigo_tac.txt")
