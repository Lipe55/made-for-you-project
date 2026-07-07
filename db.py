"""
Módulo de banco de dados - Sistema de Estoque/Venda de Bebidas
Usa SQLite (não precisa instalar nada, já vem com o Python).
"""

import sqlite3
from datetime import datetime
import os
import sys

# ── Resolve o diretório base corretamente tanto no .py quanto no .exe ────────
#
# Quando o PyInstaller empacota com --onefile, ele extrai tudo num diretório
# temporário (ex: C:\Temp\_MEI12345\) que some ao fechar o programa.
# sys.executable aponta para o .exe de verdade, então usamos ele como base
# para salvar o banco de dados ao lado do executável — e os dados persistem.
#
# Quando rodando como .py normal (VSCode, terminal), __file__ já funciona certo.
#
if getattr(sys, "frozen", False):
    # Rodando como .exe gerado pelo PyInstaller
    BASE_DIR = os.path.dirname(sys.executable)
else:
    # Rodando como script .py normal
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CAMINHO_BD = os.path.join(BASE_DIR, "estoque_bar.db")


def conectar():
    conn = sqlite3.connect(CAMINHO_BD)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def iniciar_banco():
    """Cria as tabelas caso ainda não existam."""
    conn = conectar()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS produtos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            categoria TEXT NOT NULL,
            preco REAL NOT NULL,
            estoque INTEGER NOT NULL DEFAULT 0
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS vendas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data_hora TEXT NOT NULL,
            forma_pagamento TEXT NOT NULL,
            total REAL NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS itens_venda (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            venda_id INTEGER NOT NULL,
            produto_id INTEGER NOT NULL,
            nome_produto TEXT NOT NULL,
            quantidade INTEGER NOT NULL,
            preco_unitario REAL NOT NULL,
            subtotal REAL NOT NULL,
            FOREIGN KEY (venda_id) REFERENCES vendas (id) ON DELETE CASCADE,
            FOREIGN KEY (produto_id) REFERENCES produtos (id)
        )
    """)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# PRODUTOS
# ---------------------------------------------------------------------------

def adicionar_produto(nome, categoria, preco, estoque):
    conn = conectar()
    conn.execute(
        "INSERT INTO produtos (nome, categoria, preco, estoque) VALUES (?, ?, ?, ?)",
        (nome, categoria, preco, estoque),
    )
    conn.commit()
    conn.close()


def editar_produto(produto_id, nome, categoria, preco, estoque):
    conn = conectar()
    conn.execute(
        "UPDATE produtos SET nome=?, categoria=?, preco=?, estoque=? WHERE id=?",
        (nome, categoria, preco, estoque, produto_id),
    )
    conn.commit()
    conn.close()


def excluir_produto(produto_id):
    conn = conectar()
    conn.execute("DELETE FROM produtos WHERE id=?", (produto_id,))
    conn.commit()
    conn.close()


def listar_produtos(filtro=""):
    conn = conectar()
    if filtro:
        like = f"%{filtro}%"
        rows = conn.execute(
            "SELECT * FROM produtos WHERE nome LIKE ? OR categoria LIKE ? ORDER BY nome",
            (like, like),
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM produtos ORDER BY nome").fetchall()
    conn.close()
    return rows


def buscar_produto_por_id(produto_id):
    conn = conectar()
    row = conn.execute("SELECT * FROM produtos WHERE id=?", (produto_id,)).fetchone()
    conn.close()
    return row


def atualizar_estoque(produto_id, nova_quantidade):
    conn = conectar()
    conn.execute("UPDATE produtos SET estoque=? WHERE id=?", (nova_quantidade, produto_id))
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# VENDAS
# ---------------------------------------------------------------------------

def registrar_venda(carrinho, forma_pagamento):
    """
    carrinho: lista de dicts {produto_id, nome, quantidade, preco_unitario, subtotal}
    Cria a venda, os itens, e baixa o estoque dos produtos.
    Retorna o id da venda criada.
    """
    total = sum(item["subtotal"] for item in carrinho)
    data_hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO vendas (data_hora, forma_pagamento, total) VALUES (?, ?, ?)",
        (data_hora, forma_pagamento, total),
    )
    venda_id = cur.lastrowid

    for item in carrinho:
        cur.execute(
            """INSERT INTO itens_venda
               (venda_id, produto_id, nome_produto, quantidade, preco_unitario, subtotal)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                venda_id,
                item["produto_id"],
                item["nome"],
                item["quantidade"],
                item["preco_unitario"],
                item["subtotal"],
            ),
        )
        # baixa o estoque
        cur.execute(
            "UPDATE produtos SET estoque = estoque - ? WHERE id = ?",
            (item["quantidade"], item["produto_id"]),
        )

    conn.commit()
    conn.close()
    return venda_id


# ---------------------------------------------------------------------------
# RELATÓRIOS
# ---------------------------------------------------------------------------

def total_vendido_por_dia():
    """Retorna lista de (data, total_vendido, qtd_vendas) agrupado por dia, mais recente primeiro."""
    conn = conectar()
    rows = conn.execute("""
        SELECT substr(data_hora, 1, 10) AS dia,
               SUM(total) AS total_dia,
               COUNT(*) AS qtd_vendas
        FROM vendas
        GROUP BY dia
        ORDER BY dia DESC
    """).fetchall()
    conn.close()
    return rows


def produto_mais_vendido_por_dia(dia=None):
    """
    Se dia for None, retorna o produto mais vendido (em quantidade) de cada dia que houve venda.
    Se dia for informado (YYYY-MM-DD), retorna o ranking de produtos vendidos naquele dia.
    """
    conn = conectar()
    if dia:
        rows = conn.execute("""
            SELECT iv.nome_produto,
                   SUM(iv.quantidade) AS qtd_total,
                   SUM(iv.subtotal) AS valor_total
            FROM itens_venda iv
            JOIN vendas v ON v.id = iv.venda_id
            WHERE substr(v.data_hora, 1, 10) = ?
            GROUP BY iv.nome_produto
            ORDER BY qtd_total DESC
        """, (dia,)).fetchall()
    else:
        rows = conn.execute("""
            SELECT dia, nome_produto, qtd_total, valor_total FROM (
                SELECT substr(v.data_hora, 1, 10) AS dia,
                       iv.nome_produto AS nome_produto,
                       SUM(iv.quantidade) AS qtd_total,
                       SUM(iv.subtotal) AS valor_total,
                       ROW_NUMBER() OVER (
                           PARTITION BY substr(v.data_hora, 1, 10)
                           ORDER BY SUM(iv.quantidade) DESC
                       ) AS posicao
                FROM itens_venda iv
                JOIN vendas v ON v.id = iv.venda_id
                GROUP BY dia, iv.nome_produto
            )
            WHERE posicao = 1
            ORDER BY dia DESC
        """).fetchall()
    conn.close()
    return rows


def vendas_por_forma_pagamento(dia=None):
    conn = conectar()
    if dia:
        rows = conn.execute("""
            SELECT forma_pagamento, SUM(total) AS total, COUNT(*) AS qtd
            FROM vendas
            WHERE substr(data_hora, 1, 10) = ?
            GROUP BY forma_pagamento
        """, (dia,)).fetchall()
    else:
        rows = conn.execute("""
            SELECT forma_pagamento, SUM(total) AS total, COUNT(*) AS qtd
            FROM vendas
            GROUP BY forma_pagamento
        """).fetchall()
    conn.close()
    return rows


def listar_dias_com_venda():
    conn = conectar()
    rows = conn.execute("""
        SELECT DISTINCT substr(data_hora, 1, 10) AS dia
        FROM vendas
        ORDER BY dia DESC
    """).fetchall()
    conn.close()
    return [r["dia"] for r in rows]
