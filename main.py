"""
Sistema de Estoque e PDV para Bar
----------------------------------
Tela única com 3 abas: Cadastro de Produtos | PDV (Caixa) | Relatórios

Como rodar:
    python main.py

Não precisa instalar nada além do Python (usa apenas tkinter e sqlite3,
que já vêm junto com a instalação padrão do Python).
"""

import tkinter as tk
from tkinter import ttk, messagebox
import db

CORES = {
    "fundo": "#1e1e2e",
    "card": "#2a2a3c",
    "destaque": "#f5a623",
    "texto": "#ffffff",
    "verde": "#2ecc71",
    "vermelho": "#e74c3c",
    "azul": "#3498db",
}


# ===========================================================================
# ABA 1 - CADASTRO DE PRODUTOS
# ===========================================================================
class AbaCadastro(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=15)
        self.produto_selecionado = None
        self._montar_layout()
        self.atualizar_lista()

    def _montar_layout(self):
        # --- Formulário ---
        form = ttk.LabelFrame(self, text="Dados do Produto", padding=15)
        form.pack(fill="x", pady=(0, 10))

        ttk.Label(form, text="Nome:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.ent_nome = ttk.Entry(form, width=30)
        self.ent_nome.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(form, text="Categoria:").grid(row=0, column=2, sticky="w", padx=5, pady=5)
        self.cmb_categoria = ttk.Combobox(
            form, width=18,
            values=["Cerveja", "Drink/Coquetel", "Destilado", "Refrigerante",
                    "Suco", "Água", "Vinho", "Outros"]
        )
        self.cmb_categoria.grid(row=0, column=3, padx=5, pady=5)

        ttk.Label(form, text="Preço (R$):").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.ent_preco = ttk.Entry(form, width=30)
        self.ent_preco.grid(row=1, column=1, padx=5, pady=5)

        ttk.Label(form, text="Estoque:").grid(row=1, column=2, sticky="w", padx=5, pady=5)
        self.ent_estoque = ttk.Entry(form, width=18)
        self.ent_estoque.grid(row=1, column=3, padx=5, pady=5)

        btns = ttk.Frame(form)
        btns.grid(row=2, column=0, columnspan=4, pady=(10, 0))
        ttk.Button(btns, text="Adicionar", command=self.adicionar).pack(side="left", padx=5)
        ttk.Button(btns, text="Salvar Edição", command=self.salvar_edicao).pack(side="left", padx=5)
        ttk.Button(btns, text="Excluir", command=self.excluir).pack(side="left", padx=5)
        ttk.Button(btns, text="Limpar Campos", command=self.limpar_campos).pack(side="left", padx=5)

        # --- Pesquisa ---
        pesquisa = ttk.Frame(self)
        pesquisa.pack(fill="x", pady=(0, 10))
        ttk.Label(pesquisa, text="🔍 Pesquisar:").pack(side="left", padx=(0, 5))
        self.ent_pesquisa = ttk.Entry(pesquisa, width=40)
        self.ent_pesquisa.pack(side="left", padx=5)
        self.ent_pesquisa.bind("<KeyRelease>", lambda e: self.atualizar_lista())

        # --- Tabela de Produtos ---
        colunas = ("id", "nome", "categoria", "preco", "estoque")
        self.tabela = ttk.Treeview(self, columns=colunas, show="headings", height=14)
        titulos = {"id": "ID", "nome": "Nome", "categoria": "Categoria",
                   "preco": "Preço (R$)", "estoque": "Estoque"}
        larguras = {"id": 50, "nome": 220, "categoria": 150, "preco": 100, "estoque": 90}
        for c in colunas:
            self.tabela.heading(c, text=titulos[c])
            self.tabela.column(c, width=larguras[c], anchor="center" if c != "nome" else "w")
        self.tabela.pack(fill="both", expand=True)
        self.tabela.bind("<<TreeviewSelect>>", self.selecionar_linha)

    def limpar_campos(self):
        self.produto_selecionado = None
        self.ent_nome.delete(0, tk.END)
        self.cmb_categoria.set("")
        self.ent_preco.delete(0, tk.END)
        self.ent_estoque.delete(0, tk.END)

    def _ler_formulario(self):
        nome = self.ent_nome.get().strip()
        categoria = self.cmb_categoria.get().strip()
        preco_txt = self.ent_preco.get().strip().replace(",", ".")
        estoque_txt = self.ent_estoque.get().strip()

        if not nome or not categoria or not preco_txt or not estoque_txt:
            messagebox.showwarning("Campos obrigatórios", "Preencha todos os campos antes de continuar.")
            return None
        try:
            preco = float(preco_txt)
            estoque = int(estoque_txt)
            if preco < 0 or estoque < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Erro", "Preço deve ser um número e estoque um número inteiro (não negativos).")
            return None
        return nome, categoria, preco, estoque

    def adicionar(self):
        dados = self._ler_formulario()
        if not dados:
            return
        db.adicionar_produto(*dados)
        messagebox.showinfo("Sucesso", "Produto adicionado com sucesso!")
        self.limpar_campos()
        self.atualizar_lista()
        # avisa o PDV para recarregar produtos
        self.master.master.aba_pdv.recarregar_produtos()

    def salvar_edicao(self):
        if not self.produto_selecionado:
            messagebox.showwarning("Atenção", "Selecione um produto na tabela para editar.")
            return
        dados = self._ler_formulario()
        if not dados:
            return
        db.editar_produto(self.produto_selecionado, *dados)
        messagebox.showinfo("Sucesso", "Produto atualizado com sucesso!")
        self.limpar_campos()
        self.atualizar_lista()
        self.master.master.aba_pdv.recarregar_produtos()

    def excluir(self):
        if not self.produto_selecionado:
            messagebox.showwarning("Atenção", "Selecione um produto na tabela para excluir.")
            return
        if messagebox.askyesno("Confirmar", "Tem certeza que deseja excluir este produto?"):
            db.excluir_produto(self.produto_selecionado)
            self.limpar_campos()
            self.atualizar_lista()
            self.master.master.aba_pdv.recarregar_produtos()

    def selecionar_linha(self, event):
        sel = self.tabela.selection()
        if not sel:
            return
        valores = self.tabela.item(sel[0], "values")
        self.produto_selecionado = int(valores[0])
        self.ent_nome.delete(0, tk.END)
        self.ent_nome.insert(0, valores[1])
        self.cmb_categoria.set(valores[2])
        self.ent_preco.delete(0, tk.END)
        self.ent_preco.insert(0, valores[3])
        self.ent_estoque.delete(0, tk.END)
        self.ent_estoque.insert(0, valores[4])

    def atualizar_lista(self):
        for linha in self.tabela.get_children():
            self.tabela.delete(linha)
        filtro = self.ent_pesquisa.get().strip()
        for p in db.listar_produtos(filtro):
            cor_estoque = "baixo" if p["estoque"] <= 5 else ""
            self.tabela.insert(
                "", "end",
                values=(p["id"], p["nome"], p["categoria"], f"{p['preco']:.2f}", p["estoque"]),
                tags=(cor_estoque,)
            )
        self.tabela.tag_configure("baixo", background="#5a2a2a")


# ===========================================================================
# ABA 2 - PDV (PONTO DE VENDA)
# ===========================================================================
class AbaPDV(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=15)
        self.carrinho = []  # lista de dicts
        self.produtos_cache = []
        self._montar_layout()
        self.recarregar_produtos()

    def _montar_layout(self):
        container = ttk.Frame(self)
        container.pack(fill="both", expand=True)

        # ---------- Lado esquerdo: busca de produtos ----------
        esquerda = ttk.LabelFrame(container, text="Produtos Disponíveis", padding=10)
        esquerda.pack(side="left", fill="both", expand=True, padx=(0, 10))

        topo_busca = ttk.Frame(esquerda)
        topo_busca.pack(fill="x", pady=(0, 10))
        ttk.Label(topo_busca, text="🔍 Pesquisar produto:").pack(side="left")
        self.ent_busca = ttk.Entry(topo_busca, width=30)
        self.ent_busca.pack(side="left", padx=5)
        self.ent_busca.bind("<KeyRelease>", lambda e: self.filtrar_produtos())

        colunas = ("id", "nome", "categoria", "preco", "estoque")
        self.tabela_produtos = ttk.Treeview(esquerda, columns=colunas, show="headings", height=16)
        titulos = {"id": "ID", "nome": "Nome", "categoria": "Categoria",
                   "preco": "Preço", "estoque": "Estoque"}
        larguras = {"id": 40, "nome": 180, "categoria": 110, "preco": 80, "estoque": 70}
        for c in colunas:
            self.tabela_produtos.heading(c, text=titulos[c])
            self.tabela_produtos.column(c, width=larguras[c], anchor="center" if c != "nome" else "w")
        self.tabela_produtos.pack(fill="both", expand=True)
        self.tabela_produtos.bind("<Double-1>", lambda e: self.adicionar_ao_carrinho())

        ttk.Button(esquerda, text="➕ Adicionar ao Carrinho (duplo-clique também funciona)",
                   command=self.adicionar_ao_carrinho).pack(fill="x", pady=(10, 0))

        # ---------- Lado direito: carrinho / comanda ----------
        direita = ttk.LabelFrame(container, text="🧾 Comanda / Carrinho", padding=10)
        direita.pack(side="left", fill="both", expand=True)

        colunas_c = ("produto_id", "nome", "qtd", "preco_unit", "subtotal")
        self.tabela_carrinho = ttk.Treeview(direita, columns=colunas_c, show="headings", height=12)
        titulos_c = {"produto_id": "ID", "nome": "Produto", "qtd": "Qtd",
                     "preco_unit": "Unit.", "subtotal": "Subtotal"}
        larguras_c = {"produto_id": 0, "nome": 160, "qtd": 50, "preco_unit": 70, "subtotal": 80}
        for c in colunas_c:
            self.tabela_carrinho.heading(c, text=titulos_c[c])
            self.tabela_carrinho.column(c, width=larguras_c[c],
                                         anchor="center" if c != "nome" else "w")
        self.tabela_carrinho.column("produto_id", width=0, stretch=False)  # esconde coluna id
        self.tabela_carrinho.pack(fill="both", expand=True)

        # Controles de quantidade / remover
        ctrl = ttk.Frame(direita)
        ctrl.pack(fill="x", pady=8)
        ttk.Button(ctrl, text="➖ Diminuir", command=lambda: self.alterar_quantidade(-1)).pack(side="left", padx=3)
        ttk.Button(ctrl, text="➕ Aumentar", command=lambda: self.alterar_quantidade(1)).pack(side="left", padx=3)
        ttk.Button(ctrl, text="🗑️ Remover Item", command=self.remover_item).pack(side="left", padx=3)
        ttk.Button(ctrl, text="🧹 Limpar Carrinho", command=self.limpar_carrinho).pack(side="left", padx=3)

        # Total
        self.lbl_total = ttk.Label(direita, text="TOTAL: R$ 0,00", font=("Segoe UI", 18, "bold"))
        self.lbl_total.pack(pady=10)

        # Forma de pagamento
        pag = ttk.LabelFrame(direita, text="Forma de Pagamento", padding=10)
        pag.pack(fill="x", pady=(0, 10))
        self.forma_pagamento = tk.StringVar(value="Dinheiro")
        formas = ["Dinheiro", "Pix", "Cartão de Crédito", "Cartão de Débito"]
        for f in formas:
            ttk.Radiobutton(pag, text=f, variable=self.forma_pagamento, value=f).pack(
                side="left", expand=True, padx=4)

        ttk.Button(direita, text="✅ FINALIZAR VENDA", command=self.finalizar_venda
                   ).pack(fill="x", ipady=10)

    # ---- Lógica de produtos ----
    def recarregar_produtos(self):
        self.produtos_cache = db.listar_produtos()
        self.filtrar_produtos()

    def filtrar_produtos(self):
        termo = self.ent_busca.get().strip().lower()
        for linha in self.tabela_produtos.get_children():
            self.tabela_produtos.delete(linha)
        for p in self.produtos_cache:
            if termo and termo not in p["nome"].lower() and termo not in p["categoria"].lower():
                continue
            self.tabela_produtos.insert(
                "", "end",
                values=(p["id"], p["nome"], p["categoria"], f"{p['preco']:.2f}", p["estoque"])
            )

    # ---- Lógica do carrinho ----
    def adicionar_ao_carrinho(self):
        sel = self.tabela_produtos.selection()
        if not sel:
            messagebox.showwarning("Atenção", "Selecione um produto na lista.")
            return
        valores = self.tabela_produtos.item(sel[0], "values")
        produto_id = int(valores[0])
        nome = valores[1]
        preco = float(valores[3])
        estoque_disponivel = int(valores[4])

        if estoque_disponivel <= 0:
            messagebox.showerror("Sem estoque", f"'{nome}' está sem estoque disponível.")
            return

        # já está no carrinho? aumenta quantidade
        for item in self.carrinho:
            if item["produto_id"] == produto_id:
                if item["quantidade"] + 1 > estoque_disponivel:
                    messagebox.showerror("Estoque insuficiente",
                                          f"Só há {estoque_disponivel} unidade(s) de '{nome}' em estoque.")
                    return
                item["quantidade"] += 1
                item["subtotal"] = item["quantidade"] * item["preco_unitario"]
                self._redesenhar_carrinho()
                return

        self.carrinho.append({
            "produto_id": produto_id,
            "nome": nome,
            "quantidade": 1,
            "preco_unitario": preco,
            "subtotal": preco,
        })
        self._redesenhar_carrinho()

    def _item_selecionado_carrinho(self):
        sel = self.tabela_carrinho.selection()
        if not sel:
            return None
        valores = self.tabela_carrinho.item(sel[0], "values")
        produto_id = int(valores[0])
        for item in self.carrinho:
            if item["produto_id"] == produto_id:
                return item
        return None

    def alterar_quantidade(self, delta):
        item = self._item_selecionado_carrinho()
        if not item:
            messagebox.showwarning("Atenção", "Selecione um item do carrinho.")
            return
        produto = db.buscar_produto_por_id(item["produto_id"])
        nova_qtd = item["quantidade"] + delta
        if nova_qtd <= 0:
            self.carrinho.remove(item)
        elif produto and nova_qtd > produto["estoque"]:
            messagebox.showerror("Estoque insuficiente",
                                  f"Só há {produto['estoque']} unidade(s) em estoque.")
            return
        else:
            item["quantidade"] = nova_qtd
            item["subtotal"] = nova_qtd * item["preco_unitario"]
        self._redesenhar_carrinho()

    def remover_item(self):
        item = self._item_selecionado_carrinho()
        if not item:
            messagebox.showwarning("Atenção", "Selecione um item do carrinho.")
            return
        self.carrinho.remove(item)
        self._redesenhar_carrinho()

    def limpar_carrinho(self):
        self.carrinho = []
        self._redesenhar_carrinho()

    def _redesenhar_carrinho(self):
        for linha in self.tabela_carrinho.get_children():
            self.tabela_carrinho.delete(linha)
        total = 0
        for item in self.carrinho:
            self.tabela_carrinho.insert(
                "", "end",
                values=(item["produto_id"], item["nome"], item["quantidade"],
                        f"{item['preco_unitario']:.2f}", f"{item['subtotal']:.2f}")
            )
            total += item["subtotal"]
        self.lbl_total.config(text=f"TOTAL: R$ {total:.2f}".replace(".", ","))

    def finalizar_venda(self):
        if not self.carrinho:
            messagebox.showwarning("Carrinho vazio", "Adicione produtos antes de finalizar a venda.")
            return

        forma = self.forma_pagamento.get()
        total = sum(i["subtotal"] for i in self.carrinho)

        confirmar = messagebox.askyesno(
            "Confirmar Venda",
            f"Forma de pagamento: {forma}\nTotal: R$ {total:.2f}\n\nConfirmar venda?"
        )
        if not confirmar:
            return

        db.registrar_venda(self.carrinho, forma)
        messagebox.showinfo("Venda concluída", f"Venda registrada com sucesso!\nTotal: R$ {total:.2f}")
        self.limpar_carrinho()
        self.recarregar_produtos()
        # avisa o cadastro e relatórios para atualizar
        self.master.master.aba_cadastro.atualizar_lista()
        self.master.master.aba_relatorios.atualizar_tudo()


# ===========================================================================
# ABA 3 - RELATÓRIOS
# ===========================================================================
class AbaRelatorios(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=15)
        self._montar_layout()
        self.atualizar_tudo()

    def _montar_layout(self):
        topo = ttk.Frame(self)
        topo.pack(fill="x", pady=(0, 10))
        ttk.Button(topo, text="🔄 Atualizar Relatórios", command=self.atualizar_tudo).pack(side="left")

        # --- Resumo por dia (total vendido + produto mais vendido) ---
        frame_dias = ttk.LabelFrame(self, text="📅 Vendas por Dia (mais recente primeiro)", padding=10)
        frame_dias.pack(fill="both", expand=True, pady=(0, 10))

        colunas = ("dia", "total_vendido", "qtd_vendas", "produto_top", "qtd_top")
        self.tabela_dias = ttk.Treeview(frame_dias, columns=colunas, show="headings", height=10)
        titulos = {
            "dia": "Data", "total_vendido": "Total Vendido (R$)",
            "qtd_vendas": "Nº de Vendas", "produto_top": "Produto Mais Vendido",
            "qtd_top": "Qtd. Vendida (top)"
        }
        larguras = {"dia": 100, "total_vendido": 140, "qtd_vendas": 100,
                    "produto_top": 220, "qtd_top": 130}
        for c in colunas:
            self.tabela_dias.heading(c, text=titulos[c])
            self.tabela_dias.column(c, width=larguras[c], anchor="center")
        self.tabela_dias.pack(fill="both", expand=True)
        self.tabela_dias.bind("<<TreeviewSelect>>", self._dia_selecionado)

        # --- Detalhe do dia selecionado ---
        frame_detalhe = ttk.LabelFrame(self, text="🔎 Detalhe do Dia Selecionado", padding=10)
        frame_detalhe.pack(fill="both", expand=True)

        colunas_d = ("produto", "qtd", "valor")
        self.tabela_detalhe = ttk.Treeview(frame_detalhe, columns=colunas_d, show="headings", height=8)
        for c, titulo, largura in [("produto", "Produto", 250), ("qtd", "Quantidade Vendida", 150),
                                     ("valor", "Valor Total (R$)", 150)]:
            self.tabela_detalhe.heading(c, text=titulo)
            self.tabela_detalhe.column(c, width=largura, anchor="center" if c != "produto" else "w")
        self.tabela_detalhe.pack(side="left", fill="both", expand=True)

        frame_pagamentos = ttk.Frame(frame_detalhe)
        frame_pagamentos.pack(side="left", fill="both", expand=True, padx=(10, 0))
        ttk.Label(frame_pagamentos, text="Formas de Pagamento no Dia:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.lbl_pagamentos = ttk.Label(frame_pagamentos, text="-", justify="left")
        self.lbl_pagamentos.pack(anchor="w", pady=5)

    def atualizar_tudo(self):
        for linha in self.tabela_dias.get_children():
            self.tabela_dias.delete(linha)

        totais_por_dia = {r["dia"]: (r["total_dia"], r["qtd_vendas"]) for r in db.total_vendido_por_dia()}
        top_por_dia = {r["dia"]: (r["nome_produto"], r["qtd_total"]) for r in db.produto_mais_vendido_por_dia()}

        for dia in sorted(totais_por_dia.keys(), reverse=True):
            total_dia, qtd_vendas = totais_por_dia[dia]
            produto_top, qtd_top = top_por_dia.get(dia, ("-", 0))
            self.tabela_dias.insert(
                "", "end",
                values=(dia, f"{total_dia:.2f}", qtd_vendas, produto_top, qtd_top)
            )

        for linha in self.tabela_detalhe.get_children():
            self.tabela_detalhe.delete(linha)
        self.lbl_pagamentos.config(text="-")

    def _dia_selecionado(self, event):
        sel = self.tabela_dias.selection()
        if not sel:
            return
        dia = self.tabela_dias.item(sel[0], "values")[0]

        for linha in self.tabela_detalhe.get_children():
            self.tabela_detalhe.delete(linha)
        for r in db.produto_mais_vendido_por_dia(dia):
            self.tabela_detalhe.insert("", "end", values=(r["nome_produto"], r["qtd_total"], f"{r['valor_total']:.2f}"))

        pagamentos = db.vendas_por_forma_pagamento(dia)
        if pagamentos:
            texto = "\n".join(f"{p['forma_pagamento']}: R$ {p['total']:.2f} ({p['qtd']} venda(s))" for p in pagamentos)
        else:
            texto = "Sem vendas neste dia."
        self.lbl_pagamentos.config(text=texto)


# ===========================================================================
# JANELA PRINCIPAL
# ===========================================================================
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Sistema de Estoque e PDV - Bar")
        self.geometry("1150x650")
        self.minsize(1000, 600)

        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True)

        self.aba_cadastro = AbaCadastro(notebook)
        self.aba_pdv = AbaPDV(notebook)
        self.aba_relatorios = AbaRelatorios(notebook)

        notebook.add(self.aba_cadastro, text="📦  Cadastro de Produtos")
        notebook.add(self.aba_pdv, text="🛒  PDV (Caixa)")
        notebook.add(self.aba_relatorios, text="📊  Relatórios")


def main():
    db.iniciar_banco()
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
