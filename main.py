"""Ponto de entrada do front end da linguagem Esperanta.

Uso: python main.py [arquivo.esp] [--ast]
"""
import sys

from anSintatico import analisador_sintatico
from anAST import construir_ast, imprimir_ast
from anSemantico import AnalisadorSemantico


def analisar_arquivo(caminho, mostrar_ast=False):
    """Invoca as etapas de análise e apresenta os resultados. Devolve True se não houve erros."""
    raiz, erros_lex, erros_sint = analisador_sintatico(caminho)
    if erros_lex or erros_sint:
        print("\nAnálise semântica não executada: corrija os erros léxicos/sintáticos.")
        return False

    ast = construir_ast(raiz)
    if mostrar_ast:
        print("\nAST:")
        imprimir_ast(ast)

    sem = AnalisadorSemantico()
    ok = sem.analisar(ast)

    sem.tabela.imprimir()
    if ok:
        print("\nSUCESSO: Nenhum erro semântico encontrado!")
    else:
        print(f"\nFALHA: {len(sem.erros)} erro(s) semântico(s):")
        for e in sem.erros:
            print("  -", e)
    return ok


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    ok = analisar_arquivo(args[0] if args else "teste_valido.esp", "--ast" in sys.argv)
    sys.exit(0 if ok else 1)
