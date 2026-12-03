# Compilador Esperanta

Front end (análises léxica, sintática e semântica) e geração de código de três endereços (TAC).

## Como executar

Na raiz do projeto:

```
python main.py [arquivo.esp] [saida.txt] [--ast]
```

| Comando | O que faz |
|---|---|
| `python main.py` | usa o `teste_valido.esp` e salva em `output/codigo_tac.txt` |
| `python main.py arquivo.esp` | analisa o arquivo e salva no destino padrão |
| `python main.py arquivo.esp saida.txt` | salva o TAC em `saida.txt` |
| `python main.py arquivo.esp --ast` | mostra também a AST |

O TAC só é gerado quando não há erros. Nesse caso aparece a linha `TAC salvo em ...`; se houver erros, um arquivo gerado anteriormente permanece sem alteração.

## Arquivos de teste

```
python main.py teste_valido.esp       # sem erros: gera o TAC
python main.py teste_semantico.esp    # erros semânticos: não gera
python main.py teste.esp              # erros léxicos/sintáticos: não gera
```

## Executar o TAC

Abra `Berti VM/index.html` no navegador, cole o conteúdo de `output/codigo_tac.txt`, carregue o programa e execute.
