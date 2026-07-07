# Sistema de Estoque e PDV para Bar 🍻

Sistema completo em Python com interface gráfica para controlar o estoque de bebidas,
operar um PDV (caixa) e gerar relatórios de vendas por dia.

## Como rodar

Requer apenas Python 3 instalado (não precisa instalar nenhuma biblioteca extra —
usa `tkinter` e `sqlite3`, que já vêm com o Python).

```
python main.py
```

Na primeira execução o sistema cria automaticamente o arquivo de banco de dados
`estoque_bar.db` na mesma pasta — todos os dados (produtos e vendas) ficam salvos ali
e continuam disponíveis mesmo depois de fechar o programa.

## Estrutura dos arquivos

- `db.py` — toda a lógica de banco de dados (criação de tabelas, cadastro de produtos,
  registro de vendas, consultas de relatório).
- `main.py` — interface gráfica (Tkinter), dividida em 3 abas.

## Abas do sistema

### 📦 Cadastro de Produtos
- Adicionar, editar, excluir e pesquisar produtos (por nome ou categoria).
- Cada produto tem: nome, categoria, preço e quantidade em estoque.
- Clique numa linha da tabela para carregar os dados no formulário e editar/excluir.
- Produtos com estoque ≤ 5 aparecem destacados em vermelho na lista.

### 🛒 PDV (Caixa)
- Pesquise o produto (à esquerda) e dê duplo-clique (ou use o botão) para adicionar
  ao carrinho/comanda (à direita) — simulando o cliente passando o pedido no caixa.
- No carrinho dá pra aumentar/diminuir quantidade ou remover itens.
- O total é calculado automaticamente.
- Escolha a forma de pagamento: **Dinheiro, Pix, Cartão de Crédito ou Cartão de
  Débito**.
- Ao finalizar a venda, o estoque dos produtos vendidos é baixado automaticamente
  e a venda fica registrada para os relatórios.
- O sistema impede vender mais do que há em estoque.

### 📊 Relatórios
- Tabela com o total vendido por dia, número de vendas e o produto mais vendido
  de cada dia.
- Clique num dia da lista para ver o detalhe: ranking de produtos vendidos naquele
  dia (quantidade e valor) e o total recebido por forma de pagamento.

## Possíveis melhorias futuras (caso queira evoluir)
- Impressão de cupom/comprovante da venda.
- Login de usuários/operadores de caixa.
- Exportar relatórios para Excel/PDF.
- Gráficos de vendas (ex: com `matplotlib`).
