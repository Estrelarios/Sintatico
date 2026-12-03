# Especificação Semântica — Linguagem Esperanta

Este documento define o significado dos programas Esperanta: quais programas sintaticamente corretos são válidos (semântica estática) e o que eles fazem ao executar (semântica dinâmica).

A sintaxe está em `gramatica.md`. A implementação do analisador está descrita em `DocumentacaoSemantica.md`.

## 1. Estrutura do programa

Um programa é um único bloco principal, sem funções nem parâmetros:

```
precipa() {
    comandos
}
```

Os comandos executam na ordem em que aparecem, e o programa termina ao fim do bloco. Um bloco pode ser vazio. Comentários começam com `//`, vão até o fim da linha e não têm significado.

## 2. Nomes e variáveis

- Um identificador começa com letra ou `_`, seguido de letras, dígitos ou `_`.
- Palavras reservadas, nomes de tipos e os operadores `e`, `au` e `ne` não podem ser identificadores.
- Maiúsculas e minúsculas são diferentes.
- Toda variável deve ser declarada antes do primeiro uso.
- O tipo de uma variável é definido na declaração e não muda.

## 3. Escopo e visibilidade

A Esperanta usa **escopo estático de bloco**.

1. O bloco de `precipa` é o escopo mais externo (nível 0).
2. Cada bloco de `se`, `se ne`, `dum` e `al` cria um escopo interno.
3. O comando `al` cria ainda um escopo próprio, que envolve a inicialização, a condição, a atualização e o bloco.
4. Uma variável é visível da sua declaração até o fim do escopo onde foi declarada, incluindo os escopos internos.
5. Não é permitido declarar o mesmo nome duas vezes no **mesmo** escopo.
6. Um escopo interno pode declarar um nome já existente fora dele (sombreamento). Dali até o fim do escopo interno, o nome se refere à variável interna.
7. Na declaração `tipo id = expr;`, a expressão é avaliada **antes** de `id` existir. Um `id` em `expr` se refere a uma variável de um escopo externo.

```
tuta x = 10;
se (vere) {
    tuta x = x + 1;     // o x da direita é o externo; o novo x vale 11
}
elijero(x);             // 10
```

## 4. Tipos

| Tipo | Valores | Literais |
|---|---|---|
| `tuta` | inteiros | `0`, `42` |
| `reala` | números reais | `3.5`, `0.0` |
| `karaktero` | um caractere | `'a'` |
| `bolea` | verdadeiro ou falso | `vere`, `malvere` |

- Um real exige dígitos dos dois lados do ponto.
- Não há sequências de escape em caracteres.
- Não há literais negativos: `-5` é o operador unário `-` aplicado a `5`.
- A linguagem não define limites de valor para `tuta` nem precisão para `reala`.

### 4.1 Conversão de tipo

A única conversão é **implícita**, de `tuta` para `reala`. Não há conversão explícita nem conversão de `reala` para `tuta`.

Ela ocorre:

- na declaração com valor inicial e na atribuição, quando o destino é `reala` e o valor é `tuta`;
- em operações aritméticas e relacionais que misturam `tuta` e `reala`.

### 4.2 Compatibilidade de atribuição

| Destino \ Valor | `tuta` | `reala` | `karaktero` | `bolea` |
|---|:-:|:-:|:-:|:-:|
| `tuta` | sim | não | não | não |
| `reala` | sim (converte) | sim | não | não |
| `karaktero` | não | não | sim | não |
| `bolea` | não | não | não | sim |

## 5. Expressões

### 5.1 Precedência e associatividade

Da maior para a menor precedência:

| Nível | Operadores | Associatividade |
|---|---|---|
| 1 | `-` (unário), `ne` | à direita |
| 2 | `*`, `/` | à esquerda |
| 3 | `+`, `-` | à esquerda |
| 4 | `==`, `!=`, `<`, `>` | não encadeiam |
| 5 | `e`, `au` | à esquerda, **mesma precedência** |

Parênteses alteram a ordem. Duas consequências:

- `vere au vere e malvere` equivale a `(vere au vere) e malvere`, que é falso.
- `ne x < 3` equivale a `(ne x) < 3`. Para negar a comparação, escreva `ne (x < 3)`.

### 5.2 Tipos dos operadores

| Operador | Operandos válidos | Resultado |
|---|---|---|
| `+` `-` `*` `/` | dois numéricos (`tuta` ou `reala`) | `reala` se algum for `reala`; senão `tuta` |
| `-` unário | um numérico | o mesmo tipo |
| `==` `!=` | dois numéricos, ou dois do mesmo tipo | `bolea` |
| `<` `>` | dois numéricos, ou dois `karaktero` | `bolea` |
| `e` `au` | dois `bolea` | `bolea` |
| `ne` | um `bolea` | `bolea` |

Não existem `<=`, `>=` nem `%`.

### 5.3 Avaliação

- O operando da esquerda é avaliado antes do da direita.
- `e` e `au` avaliam sempre os dois operandos (não há curto-circuito).
- Expressões não alteram variáveis.
- Divisão entre dois `tuta` é **inteira** e descarta a parte fracionária. A conversão para `reala` acontece depois, se o destino exigir:

```
tuta x = 7;
reala m = x / 2;        // 3.0
reala n = x / 2.0;      // 3.5
```

## 6. Comandos

| Comando | Restrições | Execução |
|---|---|---|
| `tipo id;` | `id` novo no escopo | cria a variável, sem valor definido |
| `tipo id = expr;` | `id` novo no escopo; `expr` compatível com `tipo` | avalia `expr` e cria a variável com o resultado |
| `id = expr;` | `id` visível; `expr` compatível | avalia `expr` e guarda em `id` |
| `se (c) {A}` | `c` é `bolea` | executa A se `c` for verdadeira |
| `se (c) {A} se ne {B}` | `c` é `bolea` | executa A se `c` for verdadeira; senão B |
| `dum (c) {A}` | `c` é `bolea` | enquanto `c` for verdadeira, executa A |
| `al (i; c; a) {A}` | ver abaixo | ver abaixo |
| `eniro(id);` | `id` visível | lê um valor da entrada e guarda em `id` |
| `elijero(id);` | `id` visível | escreve o valor de `id` |

`eniro` e `elijero` aceitam variáveis de qualquer tipo, e somente variáveis, não expressões.

### 6.1 O comando `al`

- `i` é uma declaração com valor inicial ou uma atribuição.
- `c` é uma expressão `bolea`.
- `a` é uma atribuição.

A execução segue esta ordem:

1. executa `i`, uma única vez;
2. avalia `c`; se for falsa, encerra;
3. executa o bloco A;
4. executa `a`;
5. volta ao passo 2.

Uma variável declarada em `i` não existe depois do `al`. Como o bloco é um escopo interno, ele pode sombrear essa variável; `c` e `a` continuam se referindo à de `i`.

## 7. Erros semânticos

Um programa com qualquer erro abaixo é **inválido** e não gera código. Cada mensagem começa com `Linha N:`.

| Erro | Mensagem |
|---|---|
| Redeclaração no mesmo escopo | `variável 'x' já declarada neste escopo (linha N)` |
| Variável não declarada | `variável 'x' não declarada` |
| Inicialização incompatível | `não é possível inicializar 'x' (T) com valor U` |
| Atribuição incompatível | `não é possível atribuir U a 'x' (T)` |
| Aritmética com tipo inválido | `operador '+' exige operandos numéricos, encontrado T e U` |
| `-` unário inválido | `operador '-' unário exige tuta ou reala, encontrado T` |
| `e` / `au` inválido | `operador 'e' exige operandos bolea, encontrado T e U` |
| `ne` inválido | `operador 'ne' exige bolea, encontrado T` |
| Comparação inválida | `operador '<' não se aplica a T e U` |
| Condição não booleana | `condição de 'se' deve ser bolea, encontrado T` |

Todos os erros são reportados em uma só análise. Uma expressão que já contém erro não gera novos erros derivados dele. Não há avisos.

## 8. Comportamento não definido

A linguagem **não** define, e o compilador **não** verifica:

- o valor de uma variável usada antes de receber um valor;
- o resultado de uma divisão por zero;
- o que acontece quando o dado lido por `eniro` não é do tipo da variável;
- laços que não terminam.

## 9. Divergência conhecida da implementação

As comparações **não deveriam encadear** (`gramatica.md` e seção 5.1). Porém, a tabela de parsing aceita `a < b < c`, e a construção da AST considera apenas a primeira comparação. O restante é ignorado sem mensagem: `1 < 2 < 3` é tratado como `1 < 2`.
