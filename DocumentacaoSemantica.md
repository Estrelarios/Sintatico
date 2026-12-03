# Documentação da Análise Semântica — Linguagem Esperanta

Esta documentação descreve os aspectos semânticos da linguagem **Esperanta** e como o analisador semântico os verifica.

## 1. Visão geral

O analisador semântico é a terceira fase do front end. O `main.py` invoca as etapas e apresenta os resultados:

```
código-fonte (.esp)
      │
 anSintatico.py   → chama anLexico.py (tokens) e monta a árvore de derivação (classe No)
      │
 anAST.py         → AST (descarta não-terminais auxiliares)
      │
 anSemantico.py   → erros semânticos  (usa tabelaSimbolos.py)
```

- A análise semântica **só é executada se não houver erros léxicos nem sintáticos**.
- A abordagem escolhida é a **travessia de uma AST** com uma **tabela de símbolos** (em vez de ações semânticas embutidas no parser LL(1)). O método `tipo` devolve o tipo de cada expressão a partir dos filhos (atributo sintetizado), e a tabela de símbolos funciona como ambiente herdado.
- As mensagens de erro semântico seguem o formato `Linha N: mensagem`. A análise continua após um erro, para reportar todos de uma vez.

### Arquivos

| Arquivo | Papel |
|---|---|
| `main.py` | Ponto de entrada: `analisar_arquivo` invoca as etapas e imprime os resultados. |
| `anAST.py` | Nós da AST (`Programa`, `Bloco`, `Declaracao`, `Atribuicao`, `Se`, `Dum`, `Al`, `Eniro`, `Elijero`, `BinOp`, `UnOp`, `Literal`, `Var`), `construir_ast` e `imprimir_ast`. Todo nó guarda `linha`. |
| `tabelaSimbolos.py` | `Simbolo` e `TabelaSimbolos` (pilha de escopos). |
| `anSemantico.py` | `AnalisadorSemantico`, que percorre a AST e acumula os erros. |
| `teste_valido.esp` | Programa válido: passa em todas as etapas. |
| `teste_semantico.esp` | Programa sintaticamente válido com 12 erros semânticos propositais. |
| `teste.esp` | Programa com erros léxicos e sintáticos propositais: a análise semântica não é executada. |

### Execução

```
python main.py arquivo.esp          # análise
python main.py arquivo.esp --ast    # imprime também a AST
```

Sem informar o arquivo, é analisado o `teste_valido.esp`. No Windows, defina `PYTHONIOENCODING=utf-8` para exibir os acentos corretamente. O código de saída do programa não indica o resultado: leia as mensagens.

## 2. Tabela de símbolos

Implementada como **pilha de dicionários** (um por escopo ativo).

Cada `Simbolo` possui:

| Campo | Descrição |
|---|---|
| `nome` | identificador |
| `tipo` | `tuta`, `reala`, `karaktero` ou `bolea` |
| `linha` | linha da declaração |
| `escopo` | nível de aninhamento (0 = bloco de `precipa`) |

Operações:

- `entrar_escopo()` / `sair_escopo()` — empilha e desempilha um escopo.
- `declarar(nome, tipo, linha)` — insere no escopo **atual**; devolve `None` se o nome já existe nele (redeclaração).
- `buscar(nome)` — procura do escopo mais interno ao mais externo (permite sombreamento).
- `nivel` — profundidade do escopo atual.
- `historico` — todos os símbolos declarados, na ordem, usado por `imprimir` para exibir a tabela ao final.

## 3. Escopos

- O corpo de `precipa` é o escopo de nível 0.
- Cada **bloco** `{ ... }` (de `se`, `se ne`, `dum`, `al`) abre um novo escopo.
- O comando `al` abre um escopo extra para o comando de inicialização: a variável declarada em `al (tuta t = 0; ...)` existe só dentro do `al` (condição, atualização e bloco).
- Uma variável pode ser **redeclarada em escopo interno** (sombreamento) — não é erro. Redeclarar no **mesmo** escopo é erro.
- Numa declaração, a expressão de inicialização é avaliada **antes** de declarar o nome. Assim, em `tuta x = x;`, o `x` da direita refere-se a um `x` externo; se não houver, é erro de variável não declarada.

## 4. Sistema de tipos

Tipos: `tuta` (inteiro), `reala` (real), `karaktero` (caractere), `bolea` (booleano). Não há funções, vetores nem outros tipos.

Tipos dos literais: `num_int` → `tuta`; `num_real` → `reala`; `caractere` → `karaktero`; `vere`/`malvere` → `bolea`.

### 4.1 Compatibilidade de atribuição (`destino ← origem`)

| Destino \ Origem | tuta | reala | karaktero | bolea |
|---|:-:|:-:|:-:|:-:|
| `tuta` | ✔ | ✘ | ✘ | ✘ |
| `reala` | ✔ (conversão implícita) | ✔ | ✘ | ✘ |
| `karaktero` | ✘ | ✘ | ✔ | ✘ |
| `bolea` | ✘ | ✘ | ✘ | ✔ |

Única conversão implícita: `tuta → reala` (alargamento). Aplica-se à declaração com inicialização e à atribuição.

### 4.2 Operadores

| Operador | Operandos | Resultado |
|---|---|---|
| `+ - * /` | ambos numéricos (`tuta`/`reala`) | `reala` se algum operando for `reala`; senão `tuta` |
| `-` unário | numérico | mesmo tipo do operando |
| `==` `!=` | ambos numéricos, **ou** ambos do mesmo tipo | `bolea` |
| `>` `<` | ambos numéricos, **ou** ambos `karaktero` | `bolea` |
| `e` `au` | ambos `bolea` | `bolea` |
| `ne` (unário) | `bolea` | `bolea` |

Observações:

- `bolea` não pode ser comparado com `>`/`<`; `bolea == bolea` é permitido.
- `tuta` e `reala` podem ser misturados em operações e comparações.

### 4.3 Condições

A expressão de `se`, `dum` e a condição central do `al` devem ter tipo `bolea`.

### 4.4 Propagação de erro (evitar cascata)

Existe um tipo interno especial `erro`. Quando uma subexpressão já gerou erro, ela devolve `erro` e as expressões que a contêm **não reportam novos erros** por causa dela. Assim, cada problema é reportado uma única vez.

## 5. Comandos e regras verificadas

| Comando | Verificações |
|---|---|
| `tipo id [= expr];` | nome não declarado no escopo atual; tipo da expressão compatível com o tipo declarado |
| `id = expr;` | `id` declarado (em qualquer escopo visível); tipo compatível |
| `se (c) {…} [se ne {…}]` | `c` é `bolea`; blocos em escopos próprios |
| `dum (c) {…}` | `c` é `bolea`; bloco em escopo próprio |
| `al (init; c; atualiza) {…}` | escopo próprio para `init`; `c` é `bolea`; `atualiza` é atribuição válida |
| `eniro(id);` | `id` declarado |
| `elijero(id);` | `id` declarado |

## 6. Erros semânticos

| # | Erro | Mensagem (resumo) |
|---|---|---|
| 1 | Redeclaração no mesmo escopo | `variável 'x' já declarada neste escopo (linha N)` |
| 2 | Variável não declarada | `variável 'x' não declarada` |
| 3 | Inicialização incompatível | `não é possível inicializar 'x' (tipo) com valor tipo2` |
| 4 | Atribuição incompatível | `não é possível atribuir tipo2 a 'x' (tipo)` |
| 5 | Operador aritmético com tipo inválido | `operador '+' exige operandos numéricos, encontrado A e B` |
| 6 | Operador lógico (`e`/`au`) inválido | `operador 'e' exige operandos bolea, encontrado A e B` |
| 7 | `ne` fora de bolea | `operador 'ne' exige bolea, encontrado T` |
| 8 | `-` unário fora de numérico | `operador '-' unário exige tuta ou reala, encontrado T` |
| 9 | Relacional inválido | `operador '<' não se aplica a A e B` |
| 10 | Condição não booleana | `condição de 'se' deve ser bolea, encontrado T` |

O analisador não emite avisos: todo problema reportado é um erro.

## 7. Exemplo

Trechos de `teste_semantico.esp`:

```
tuta x = 0;
tuta x = 1;        // erro 1: redeclaração
tuta i = 2.5;      // erro 3: reala → tuta
reala r = 1;       // ok: tuta → reala
bolea b = 5;       // erro 3: tuta → bolea
karaktero c = 'a';
y = 3;             // erro 2: y não declarada
x = vere;          // erro 4: bolea → tuta
b = x + c;         // erro 5: tuta + karaktero
b = ne x;          // erro 7: ne em tuta
b = x < 10 e r;    // erro 6: bolea e reala
se (x) {           // erro 10: condição tuta
    elijero(z);    // erro 2: z não declarada
}
dum (x + 1) {      // erro 10: condição tuta
    tuta x = 3;    // ok: sombreamento em escopo interno
}
al (tuta t = 0; t < 10; t = t + 1) {
    elijero(t);
}
elijero(t);        // erro 2: t fora do escopo do al
```

O arquivo produz 12 erros.

## 8. Limitações e trabalhos futuros

- Não há análise de inicialização: usar uma variável declarada sem valor não é reportado.
- Divisão por zero não é verificada.
- Variáveis declaradas e nunca usadas não são reportadas.
- A AST não guarda a ligação entre cada variável usada e a sua entrada na tabela de símbolos.
- Sem testes automatizados: a validação é feita pelos arquivos `.esp` de teste.
- A geração de código intermediário poderá reaproveitar a AST.
