"""Caderno de Aulas - bloco de notas para aulas de cursos, bootcamps e faculdade."""
import datetime as dt
import json
import os
import re
import shutil
import uuid
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog

APP_NOME = "Caderno de Aulas"
PASTA_DADOS = os.environ.get("CADERNO_DADOS") or os.path.join(
    os.environ.get("APPDATA", os.path.expanduser("~")), "CadernoDeAulas")
ARQUIVO = os.path.join(PASTA_DADOS, "aulas.json")

CORES = {"Amarelo": "#fff176", "Verde": "#b9f6ca", "Rosa": "#f8bbd0", "Azul": "#b3e5fc"}
FILTROS = ("Todas", "Em andamento", "Concluídas")
SEM_CURSO = "Sem curso"

FUNDO = "#ffffff"
LATERAL = "#eef0f4"
BORDA = "#d0d4dc"
AZUL = "#3d6ee0"
VERDE = "#2e7d32"
CINZA = "#8a8f99"
FONTE = "Segoe UI"


def agora():
    return dt.datetime.now().isoformat(timespec="minutes")


def fmt(iso):
    return dt.datetime.fromisoformat(iso).strftime("%d/%m/%Y %H:%M") if iso else ""


def novo_id():
    return uuid.uuid4().hex


class Dica:
    """Pequena caixa de ajuda que aparece ao passar o mouse."""

    def __init__(self, widget, texto):
        self.w, self.texto, self.tip = widget, texto, None
        widget.bind("<Enter>", self.mostrar, add="+")
        widget.bind("<Leave>", self.esconder, add="+")

    def mostrar(self, _):
        x = self.w.winfo_rootx() + 10
        y = self.w.winfo_rooty() + self.w.winfo_height() + 4
        self.tip = tk.Toplevel(self.w)
        self.tip.wm_overrideredirect(True)
        self.tip.geometry(f"+{x}+{y}")
        tk.Label(self.tip, text=self.texto, bg="#333", fg="white",
                 padx=6, pady=3, font=(FONTE, 9)).pack()

    def esconder(self, _):
        if self.tip:
            self.tip.destroy()
            self.tip = None


class Caderno:
    def __init__(self, root):
        self.root = root
        self.escala = root.winfo_fpixels("1i") / 96
        self.atual = None
        self.cor_atual = "Amarelo"
        self._job = None
        self.carregando = False
        self.dados = self._carregar()
        self._estilos()
        self._montar()
        self._atalhos()
        self.alternar_lateral(self.dados.get("lateral_recolhida", False), salvar=False)
        primeira = self._primeira_aula()
        if primeira:
            self.abrir(primeira["id"])
        else:
            self._sem_aula()
        root.protocol("WM_DELETE_WINDOW", self.fechar)

    def _px(self, n):
        return int(n * self.escala)

    # ---------- dados ----------
    def _carregar(self):
        dados = {}
        try:
            with open(ARQUIVO, encoding="utf-8") as f:
                dados = json.load(f)
            if "cursos" not in dados and dados.get("aulas"):
                # Primeira vez na versão com cursos: guarda uma cópia do arquivo antigo.
                try:
                    shutil.copy2(ARQUIVO, os.path.join(PASTA_DADOS, "aulas.backup-v1.json"))
                except OSError:
                    pass
        except FileNotFoundError:
            pass
        except (json.JSONDecodeError, OSError):
            try:
                os.replace(ARQUIVO, ARQUIVO + ".corrompido")
            except OSError:
                pass
            messagebox.showwarning(APP_NOME, "O arquivo de anotações estava danificado. "
                                   "Uma cópia foi guardada como 'aulas.json.corrompido'.")
            dados = {}
        return self._migrar(dados)

    @staticmethod
    def _migrar(d):
        """Garante que toda aula pertence a um curso (agrupa as antigas pelo nome do curso)."""
        d.setdefault("aulas", [])
        if "cursos" not in d:
            d["aulas"].reverse()  # a versão antiga guardava a mais nova primeiro
            d["cursos"] = []
        cursos = d["cursos"]
        ids = {c["id"] for c in cursos}
        por_nome = {c["nome"].strip().lower(): c for c in cursos}
        for a in d["aulas"]:
            a.setdefault("marcas", {})
            if a.get("curso_id") in ids:
                continue
            nome = (a.get("curso") or "").strip() or SEM_CURSO
            c = por_nome.get(nome.lower())
            if not c:
                c = {"id": novo_id(), "nome": nome, "aberto": True}
                cursos.append(c)
                ids.add(c["id"])
                por_nome[nome.lower()] = c
            a["curso_id"] = c["id"]
        return d

    def salvar(self, *_):
        if self._job:
            self.root.after_cancel(self._job)
            self._job = None
        self._coletar()
        nomes = {c["id"]: c["nome"] for c in self.dados["cursos"]}
        for a in self.dados["aulas"]:
            a["curso"] = nomes.get(a["curso_id"], "")  # mantém compatível com a versão 1.0
        try:
            os.makedirs(PASTA_DADOS, exist_ok=True)
            tmp = ARQUIVO + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.dados, f, ensure_ascii=False, indent=2)
            os.replace(tmp, ARQUIVO)
            self._status(f"Salvo às {dt.datetime.now():%H:%M:%S}")
        except OSError as e:
            self._status(f"Erro ao salvar: {e}")

    def _agendar(self, silencioso=False):
        if self._job:
            self.root.after_cancel(self._job)
        self._job = self.root.after(800, self.salvar)
        if not silencioso:
            self._status("Editando…")

    def _aula(self, id_):
        return next((a for a in self.dados["aulas"] if a["id"] == id_), None)

    def _curso(self, id_):
        return next((c for c in self.dados["cursos"] if c["id"] == id_), None)

    def _aulas_do_curso(self, cid):
        return [a for a in self.dados["aulas"] if a["curso_id"] == cid]

    def _primeira_aula(self):
        for c in self.dados["cursos"]:
            aulas = self._aulas_do_curso(c["id"])
            if aulas:
                return aulas[0]
        return None

    def _tags(self):
        return ["hl_" + n for n in CORES] + ["bold"]

    def _off(self, idx):
        r = self.text.count("1.0", str(idx), "chars")
        if r is None:
            return 0
        return r if isinstance(r, int) else r[0]

    def _coletar(self):
        """Copia o conteúdo do editor (texto + destaques) para a aula atual."""
        if not self.atual:
            return
        self.atual["texto"] = self.text.get("1.0", "end-1c")
        marcas = {}
        for tag in self._tags():
            r = self.text.tag_ranges(tag)
            faixas = [[self._off(r[i]), self._off(r[i + 1])] for i in range(0, len(r), 2)]
            if faixas:
                marcas[tag] = faixas
        self.atual["marcas"] = marcas

    # ---------- interface ----------
    def _estilos(self):
        st = ttk.Style(self.root)
        st.theme_use("clam")
        st.configure(".", font=(FONTE, 10), background=FUNDO)
        st.configure("TFrame", background=FUNDO)
        st.configure("TLabel", background=FUNDO, foreground="#1f2430")
        st.configure("Lateral.TFrame", background=LATERAL)
        st.configure("Lateral.TLabel", background=LATERAL)
        st.configure("Titulo.TLabel", background=LATERAL, font=(FONTE, 14, "bold"))
        st.configure("Rotulo.TLabel", foreground="#6b7280", font=(FONTE, 9, "bold"))
        st.configure("Data.TLabel", foreground=CINZA)
        st.configure("Status.TLabel", foreground="#6b7280", font=(FONTE, 9))
        st.configure("Banner.TLabel", background="#e3f6e8", foreground=VERDE,
                     padding=(10, 6), font=(FONTE, 10, "bold"))
        st.configure("TButton", padding=(10, 5))
        st.configure("Seta.TButton", padding=(4, 1), font=(FONTE, 13, "bold"))
        st.configure("Azul.TButton", background=AZUL, foreground="white", bordercolor=AZUL)
        st.map("Azul.TButton", background=[("pressed", "#2c56b8"), ("active", "#5580ea")])
        st.configure("Concluir.TButton", background=VERDE, foreground="white", bordercolor=VERDE)
        st.map("Concluir.TButton", background=[("pressed", "#1e5a22"), ("active", "#388e3c")])
        st.configure("Horizontal.TProgressbar", background=VERDE, troughcolor="#dfe3ea",
                     bordercolor=LATERAL, lightcolor=VERDE, darkcolor=VERDE)
        st.map("TCombobox", fieldbackground=[("readonly", "white")],
               selectbackground=[("readonly", "white")], selectforeground=[("readonly", "#1f2430")])
        st.configure("Aulas.Treeview", background="white", fieldbackground="white",
                     font=(FONTE, 10), rowheight=self._px(26), bordercolor=BORDA)
        st.map("Aulas.Treeview", background=[("selected", AZUL)], foreground=[("selected", "white")])
        st.configure("Sash", sashthickness=self._px(5), gripcount=0, background=LATERAL)

    def _montar(self):
        r = self.root
        r.title(APP_NOME)
        r.geometry(f"{self._px(1180)}x{self._px(720)}")
        r.minsize(self._px(820), self._px(500))
        r.configure(bg=FUNDO)
        r.columnconfigure(0, weight=1)
        r.rowconfigure(0, weight=1)
        # A barra lateral e a área de texto ficam num painel com divisória arrastável.
        self.pw = ttk.Panedwindow(r, orient="horizontal")
        self.pw.grid(row=0, column=0, sticky="nsew")

        # --- barra lateral ---
        lat = ttk.Frame(self.pw, style="Lateral.TFrame", padding=12)
        self.lat = lat
        lat.columnconfigure((0, 1), weight=1)
        lat.rowconfigure(5, weight=1)
        topo = ttk.Frame(lat, style="Lateral.TFrame")
        topo.grid(row=0, columnspan=2, sticky="ew", pady=(0, 10))
        topo.columnconfigure(0, weight=1)
        ttk.Label(topo, text="Meus cursos", style="Titulo.TLabel").grid(row=0, column=0, sticky="w")
        b = ttk.Button(topo, text="«", width=3, style="Seta.TButton", command=self.alternar_lateral)
        b.grid(row=0, column=1, sticky="e")
        Dica(b, "Minimizar a aba (Ctrl+L)")
        b = ttk.Button(lat, text="+  Novo curso", command=self.novo_curso)
        b.grid(row=1, column=0, sticky="ew", padx=(0, 4))
        Dica(b, "Criar um curso (Ctrl+Shift+N)")
        b = ttk.Button(lat, text="+  Nova aula", style="Azul.TButton", command=self.nova_aula)
        b.grid(row=1, column=1, sticky="ew", padx=(4, 0))
        Dica(b, "Criar uma aula no curso selecionado (Ctrl+N)")
        ttk.Label(lat, text="Buscar", style="Lateral.TLabel").grid(row=2, columnspan=2, sticky="w", pady=(12, 2))
        self.busca = tk.StringVar()
        self.busca.trace_add("write", lambda *_: self.atualizar_lista())
        ttk.Entry(lat, textvariable=self.busca).grid(row=3, columnspan=2, sticky="ew")
        self.filtro = tk.StringVar(value=FILTROS[0])
        cb = ttk.Combobox(lat, textvariable=self.filtro, values=FILTROS, state="readonly")
        cb.grid(row=4, columnspan=2, sticky="ew", pady=8)
        cb.bind("<<ComboboxSelected>>", lambda e: (cb.selection_clear(), self.atualizar_lista()))

        caixa = ttk.Frame(lat, style="Lateral.TFrame")
        caixa.grid(row=5, columnspan=2, sticky="nsew")
        caixa.rowconfigure(0, weight=1)
        caixa.columnconfigure(0, weight=1)
        self.arvore = ttk.Treeview(caixa, style="Aulas.Treeview", show="tree",
                                   columns=("prog",), selectmode="browse")
        self.arvore.column("#0", width=self._px(250), minwidth=self._px(120), stretch=True)
        self.arvore.column("prog", width=self._px(44), minwidth=self._px(44), stretch=False, anchor="e")
        self.arvore.tag_configure("curso", font=(FONTE, 10, "bold"))
        self.arvore.tag_configure("feita", foreground=VERDE)
        self.arvore.tag_configure("vazio", foreground=CINZA, font=(FONTE, 9, "italic"))
        sb = ttk.Scrollbar(caixa, command=self.arvore.yview)
        self.arvore.configure(yscrollcommand=sb.set)
        self.arvore.grid(row=0, column=0, sticky="nsew")
        sb.grid(row=0, column=1, sticky="ns")
        self.arvore.bind("<<TreeviewSelect>>", self._ao_selecionar)
        self.arvore.bind("<<TreeviewOpen>>", lambda e: self._ao_abrir_fechar(True))
        self.arvore.bind("<<TreeviewClose>>", lambda e: self._ao_abrir_fechar(False))
        self.arvore.bind("<Button-3>", self._menu)
        self.arvore.bind("<F2>", lambda e: self._renomear_selecionado())
        self.arvore.bind("<Delete>", lambda e: self.excluir())

        self.lbl_prog = ttk.Label(lat, style="Lateral.TLabel")
        self.lbl_prog.grid(row=6, columnspan=2, sticky="w", pady=(12, 3))
        self.prog = ttk.Progressbar(lat, mode="determinate")
        self.prog.grid(row=7, columnspan=2, sticky="ew")
        b = ttk.Button(lat, text="Excluir", command=self.excluir)
        b.grid(row=8, columnspan=2, sticky="ew", pady=(12, 0))
        Dica(b, "Exclui a aula ou o curso selecionado (Delete)")

        # --- aba minimizada (faixa estreita) ---
        self.faixa = ttk.Frame(self.pw, style="Lateral.TFrame", padding=(6, 12))
        b = ttk.Button(self.faixa, text="»", width=3, style="Seta.TButton", command=self.alternar_lateral)
        b.pack(side="top")
        Dica(b, "Mostrar Meus cursos (Ctrl+L)")
        b = ttk.Button(self.faixa, text="+", width=3, style="Azul.TButton", command=self.nova_aula)
        b.pack(side="top", pady=8)
        Dica(b, "Nova aula (Ctrl+N)")
        self.lbl_faixa = ttk.Label(self.faixa, style="Lateral.TLabel", foreground=VERDE,
                                   font=(FONTE, 9, "bold"))
        self.lbl_faixa.pack(side="top")
        Dica(self.lbl_faixa, "Aulas concluídas / total")

        # --- área principal ---
        main = ttk.Frame(self.pw, padding=(20, 14))
        self.pw.add(main, weight=1)
        main.columnconfigure(0, weight=1)
        main.rowconfigure(5, weight=1)

        ttk.Label(main, text="TEMA DA AULA", style="Rotulo.TLabel").grid(row=0, sticky="w")
        self.tema = tk.StringVar()
        self.tema.trace_add("write", self._ao_editar_tema)
        self.ent_tema = ttk.Entry(main, textvariable=self.tema, font=(FONTE, 17, "bold"))
        self.ent_tema.grid(row=1, sticky="ew", pady=(2, 8))

        linha = ttk.Frame(main)
        linha.grid(row=2, sticky="ew")
        linha.columnconfigure(2, weight=1)
        ttk.Label(linha, text="Curso:").grid(row=0, column=0, padx=(0, 6))
        self.cb_curso = ttk.Combobox(linha, state="readonly", width=40)
        self.cb_curso.grid(row=0, column=1, sticky="w")
        self.cb_curso.bind("<<ComboboxSelected>>", self._mover_aula)
        Dica(self.cb_curso, "Troque para mover esta aula para outro curso")
        self.lbl_data = ttk.Label(linha, style="Data.TLabel")
        self.lbl_data.grid(row=0, column=2, sticky="e", padx=(14, 0))

        self.banner = ttk.Label(main, style="Banner.TLabel")
        self.banner.grid(row=3, sticky="ew", pady=(10, 0))
        self.banner.grid_remove()

        barra = ttk.Frame(main)
        barra.grid(row=4, sticky="ew", pady=(10, 8))
        self.btn_concluir = ttk.Button(barra, command=self.alternar_conclusao)
        self.btn_concluir.pack(side="left")
        Dica(self.btn_concluir, "Marcar/desmarcar a aula como concluída (Ctrl+Enter)")
        ttk.Separator(barra, orient="vertical").pack(side="left", fill="y", padx=12)
        ttk.Label(barra, text="Marca-texto:").pack(side="left", padx=(0, 6))
        self.botoes_cor = {}
        for i, (nome, cor) in enumerate(CORES.items(), start=1):
            b = tk.Button(barra, bg=cor, activebackground=cor, width=3, bd=1,
                          relief="raised", cursor="hand2", command=lambda n=nome: self.marcar(n))
            b.pack(side="left", padx=2, ipady=2)
            Dica(b, f"Destacar em {nome.lower()} (Ctrl+{i})")
            self.botoes_cor[nome] = b
        b_rem = ttk.Button(barra, text="Remover destaque", command=self.remover_destaque)
        b_rem.pack(side="left", padx=(8, 0))
        Dica(b_rem, "Remove o destaque do trecho selecionado (ou do trecho onde está o cursor)")
        ttk.Separator(barra, orient="vertical").pack(side="left", fill="y", padx=12)
        b_neg = ttk.Button(barra, text="Negrito", command=self.negrito)
        b_neg.pack(side="left")
        Dica(b_neg, "Negrito (Ctrl+B)")
        b_exp = ttk.Button(barra, text="Exportar .txt", command=self.exportar)
        b_exp.pack(side="right")
        Dica(b_exp, "Salvar uma cópia desta aula como arquivo de texto")
        self.botoes_edicao = [self.btn_concluir, b_rem, b_neg, b_exp]
        self._marcar_botao_cor()

        quadro = ttk.Frame(main)
        quadro.grid(row=5, sticky="nsew")
        quadro.rowconfigure(0, weight=1)
        quadro.columnconfigure(0, weight=1)
        self.text = tk.Text(quadro, wrap="word", undo=True, font=(FONTE, 12), padx=16, pady=12,
                            relief="flat", bd=0, highlightthickness=1, highlightbackground=BORDA,
                            highlightcolor=AZUL, spacing1=2, spacing3=4, insertwidth=2,
                            selectbackground="#c7d7fb", inactiveselectbackground="#dde6fb",
                            selectforeground="black")
        sb2 = ttk.Scrollbar(quadro, command=self.text.yview)
        self.text.configure(yscrollcommand=sb2.set)
        self.text.grid(row=0, column=0, sticky="nsew")
        sb2.grid(row=0, column=1, sticky="ns")
        for nome, cor in CORES.items():
            self.text.tag_configure("hl_" + nome, background=cor)
        self.text.tag_configure("bold", font=(FONTE, 12, "bold"))
        self.text.tag_configure("dica", foreground=CINZA, font=(FONTE, 13, "italic"),
                                justify="center", spacing1=self._px(80))
        self.text.tag_raise("sel")
        self.text.bind("<<Modified>>", self._ao_modificar)

        self.status = ttk.Label(main, style="Status.TLabel",
                                text="Dica: clique com o botão direito num curso para criar aulas, "
                                     "renomear ou excluir.")
        self.status.grid(row=6, sticky="w", pady=(6, 0))

    def _atalhos(self):
        def ligar(seqs, fn):
            h = lambda e: (fn(), "break")[1]
            for s in seqs:
                self.root.bind_all(s, h)
                self.text.bind(s, h)
        ligar(("<Control-n>",), self.nova_aula)
        ligar(("<Control-N>",), self.novo_curso)
        ligar(("<Control-s>", "<Control-S>"), self.salvar)
        ligar(("<Control-b>", "<Control-B>"), self.negrito)
        ligar(("<Control-m>", "<Control-M>"), lambda: self.marcar(self.cor_atual))
        ligar(("<Control-Return>",), self.alternar_conclusao)
        ligar(("<Control-l>", "<Control-L>"), self.alternar_lateral)
        for i, nome in enumerate(CORES, start=1):
            ligar((f"<Control-Key-{i}>",), lambda n=nome: self.marcar(n))

    def _status(self, msg):
        self.status.configure(text=msg)

    def _titulo(self):
        if not self.atual:
            self.root.title(APP_NOME)
            return
        tema = self.atual["tema"].strip()
        self.root.title(f"{tema or 'Aula sem tema'} — {APP_NOME}")

    def _marcar_botao_cor(self):
        for nome, b in self.botoes_cor.items():
            sel = nome == self.cor_atual
            b.configure(relief="sunken" if sel else "raised", bd=2 if sel else 1)

    def _habilitar(self, ligado):
        estado = ["!disabled"] if ligado else ["disabled"]
        self.ent_tema.state(estado)
        self.cb_curso.state(["!disabled", "readonly"] if ligado else ["disabled"])
        for b in self.botoes_edicao:
            b.state(estado)
        for b in self.botoes_cor.values():
            b.configure(state="normal" if ligado else "disabled")
        self.text.configure(state="normal")

    def alternar_lateral(self, recolher=None, salvar=True):
        """Minimiza ou mostra a aba 'Meus cursos'."""
        if recolher is None:
            recolher = not self.dados.get("lateral_recolhida", False)
        self.dados["lateral_recolhida"] = recolher
        mostrar, esconder = (self.faixa, self.lat) if recolher else (self.lat, self.faixa)
        paineis = [str(p) for p in self.pw.panes()]
        if str(esconder) in paineis:
            self.pw.forget(esconder)
        if str(mostrar) not in paineis:
            self.pw.insert(0, mostrar, weight=0)
        if salvar:
            self.salvar()

    # ---------- lista de cursos e aulas ----------
    @staticmethod
    def _rotulo_aula(a):
        return ("✔  " if a["concluida"] else "○  ") + (a["tema"].strip() or "(aula sem tema)")

    def _passa(self, a, termo, filtro):
        if filtro == "Em andamento" and a["concluida"]:
            return False
        if filtro == "Concluídas" and not a["concluida"]:
            return False
        if termo:
            texto = self.text.get("1.0", "end-1c") if a is self.atual else a["texto"]
            return termo in f"{a['tema']} {texto}".lower()
        return True

    def atualizar_lista(self):
        termo = self.busca.get().strip().lower()
        filtro = self.filtro.get()
        filtrando = bool(termo) or filtro != FILTROS[0]
        arv = self.arvore
        arv.delete(*arv.get_children())
        for c in self.dados["cursos"]:
            aulas = self._aulas_do_curso(c["id"])
            nome_bate = bool(termo) and termo in c["nome"].lower()
            if nome_bate:
                visiveis = [a for a in aulas if self._passa(a, "", filtro)]
            else:
                visiveis = [a for a in aulas if self._passa(a, termo, filtro)]
            if filtrando and not visiveis and not nome_bate:
                continue
            feitas = sum(a["concluida"] for a in aulas)
            cid = "c:" + c["id"]
            arv.insert("", "end", iid=cid, text=c["nome"], values=(f"{feitas}/{len(aulas)}",),
                       open=c.get("aberto", True) or filtrando, tags=("curso",))
            if not aulas:
                arv.insert(cid, "end", iid="v:" + c["id"], text="+ adicionar a primeira aula",
                           tags=("vazio",))
            for a in visiveis:
                arv.insert(cid, "end", iid="a:" + a["id"], text=self._rotulo_aula(a),
                           tags=("feita",) if a["concluida"] else ())
        if self.atual and arv.exists("a:" + self.atual["id"]):
            arv.selection_set("a:" + self.atual["id"])
            arv.see("a:" + self.atual["id"])
        total = len(self.dados["aulas"])
        feitas = sum(a["concluida"] for a in self.dados["aulas"])
        self.lbl_prog.configure(text=f"{feitas} de {total} aula(s) concluída(s)")
        self.prog.configure(maximum=max(total, 1), value=feitas)
        self.lbl_faixa.configure(text=f"{feitas}/{total}")
        self._sincronizar_cb_curso()

    def _sincronizar_cb_curso(self):
        cursos = self.dados["cursos"]
        self.cb_curso.configure(values=[c["nome"] for c in cursos])
        if self.atual:
            idx = next((i for i, c in enumerate(cursos) if c["id"] == self.atual["curso_id"]), -1)
            if idx >= 0:
                self.cb_curso.current(idx)
        else:
            self.cb_curso.set("")

    def _ao_selecionar(self, _):
        sel = self.arvore.selection()
        if not sel:
            return
        iid = sel[0]
        if iid.startswith("a:"):
            self.abrir(iid[2:])
        elif iid.startswith("v:"):
            self.root.after_idle(lambda: self.nova_aula(curso_id=iid[2:]))

    def _ao_abrir_fechar(self, aberto):
        iid = self.arvore.focus()
        if iid.startswith("c:"):
            c = self._curso(iid[2:])
            if c and c.get("aberto", True) != aberto:
                c["aberto"] = aberto
                self._agendar(silencioso=True)

    def _menu(self, e):
        iid = self.arvore.identify_row(e.y)
        if not iid:
            return
        m = tk.Menu(self.root, tearoff=0)
        if iid[:2] in ("c:", "v:"):
            cid = iid[2:]
            m.add_command(label="Nova aula neste curso", command=lambda: self.nova_aula(curso_id=cid))
            m.add_command(label="Renomear curso…", command=lambda: self.renomear_curso(cid))
            m.add_separator()
            m.add_command(label="Excluir curso…", command=lambda: self.excluir_curso(cid))
        else:
            aid = iid[2:]
            self.abrir(aid)
            a = self._aula(aid)
            m.add_command(label="Reabrir aula" if a["concluida"] else "Concluir aula",
                          command=self.alternar_conclusao)
            m.add_command(label="Nova aula neste curso",
                          command=lambda: self.nova_aula(curso_id=a["curso_id"]))
            m.add_separator()
            m.add_command(label="Excluir aula…", command=lambda: self.excluir_aula(aid))
        m.tk_popup(e.x_root, e.y_root)

    # ---------- cursos ----------
    def novo_curso(self):
        nome = simpledialog.askstring("Novo curso", "Nome do curso:", parent=self.root)
        nome = (nome or "").strip()
        if not nome:
            return None
        c = {"id": novo_id(), "nome": nome, "aberto": True}
        self.dados["cursos"].append(c)
        self.busca.set("")
        self.filtro.set(FILTROS[0])
        self.atualizar_lista()
        self.arvore.selection_set("c:" + c["id"])
        self.arvore.see("c:" + c["id"])
        self.salvar()
        self._status(f"Curso \"{nome}\" criado. Agora clique em + Nova aula para adicionar a primeira aula.")
        return c["id"]

    def _renomear_selecionado(self):
        sel = self.arvore.selection()
        if sel and sel[0].startswith("c:"):
            self.renomear_curso(sel[0][2:])

    def renomear_curso(self, cid):
        c = self._curso(cid)
        if not c:
            return
        nome = simpledialog.askstring("Renomear curso", "Novo nome do curso:",
                                      initialvalue=c["nome"], parent=self.root)
        nome = (nome or "").strip()
        if nome and nome != c["nome"]:
            c["nome"] = nome
            self.atualizar_lista()
            self.salvar()

    def excluir_curso(self, cid):
        c = self._curso(cid)
        if not c:
            return
        n = len(self._aulas_do_curso(cid))
        msg = f"Excluir o curso \"{c['nome']}\"" + (f" e suas {n} aula(s)" if n else "") + \
              "?\nIsso não pode ser desfeito."
        if not messagebox.askyesno(APP_NOME, msg, icon="warning"):
            return
        self.dados["aulas"] = [a for a in self.dados["aulas"] if a["curso_id"] != cid]
        self.dados["cursos"].remove(c)
        if self.atual and self.atual["curso_id"] == cid:
            self.atual = None
            prox = self._primeira_aula()
            if prox:
                self.abrir(prox["id"])
            else:
                self._sem_aula()
        else:
            self.atualizar_lista()
        self.salvar()

    def _mover_aula(self, _):
        self.cb_curso.selection_clear()
        idx = self.cb_curso.current()
        if idx < 0 or not self.atual:
            return
        c = self.dados["cursos"][idx]
        if c["id"] == self.atual["curso_id"]:
            return
        self.atual["curso_id"] = c["id"]
        c["aberto"] = True
        self.atualizar_lista()
        self.salvar()
        self._status(f"Aula movida para \"{c['nome']}\".")

    # ---------- aulas ----------
    def _curso_alvo(self):
        sel = self.arvore.selection()
        if sel:
            iid = sel[0]
            if iid[:2] in ("c:", "v:"):
                return iid[2:]
            a = self._aula(iid[2:])
            if a:
                return a["curso_id"]
        if self.atual:
            return self.atual["curso_id"]
        if self.dados["cursos"]:
            return self.dados["cursos"][0]["id"]
        return None

    def nova_aula(self, curso_id=None, focar=True):
        cid = curso_id or self._curso_alvo()
        if not cid or not self._curso(cid):
            cid = self.novo_curso()
            if not cid:
                return
        self._coletar()
        aula = {"id": novo_id(), "curso_id": cid, "tema": "", "criada": agora(),
                "concluida": False, "concluida_em": None, "texto": "", "marcas": {}}
        self.dados["aulas"].append(aula)
        self._curso(cid)["aberto"] = True
        if self.filtro.get() == "Concluídas":
            self.filtro.set(FILTROS[0])
        if self.busca.get():
            self.busca.set("")
        self.abrir(aula["id"])
        self.salvar()
        if focar:
            self.ent_tema.focus_set()

    def abrir(self, id_):
        if self.atual and self.atual["id"] == id_:
            return
        aula = self._aula(id_)
        if not aula:
            return
        self._coletar()
        self.atual = aula
        self._habilitar(True)
        self.carregando = True
        self.tema.set(aula["tema"])
        self.text.delete("1.0", "end")
        self.text.insert("1.0", aula["texto"])
        for tag, faixas in aula.get("marcas", {}).items():
            for s, e in faixas:
                self.text.tag_add(tag, f"1.0 + {s} chars", f"1.0 + {e} chars")
        self.text.edit_reset()
        self.text.edit_modified(False)
        self.text.mark_set("insert", "1.0")
        self.carregando = False
        self.lbl_data.configure(text="Criada em " + fmt(aula["criada"]))
        self._atualizar_conclusao_ui()
        self._titulo()
        self.atualizar_lista()

    def _sem_aula(self):
        """Estado vazio: nenhuma aula para mostrar."""
        self.atual = None
        self.carregando = True
        self.tema.set("")
        self._habilitar(False)
        self.text.delete("1.0", "end")
        dica = ("Crie um curso em “+ Novo curso”\ne depois adicione aulas com “+ Nova aula”."
                if not self.dados["cursos"] else
                "Clique em “+ Nova aula” para adicionar uma aula ao curso.")
        self.text.insert("1.0", dica, "dica")
        self.text.edit_reset()
        self.text.edit_modified(False)
        self.text.configure(state="disabled")
        self.carregando = False
        self.lbl_data.configure(text="")
        self._atualizar_conclusao_ui()
        self._titulo()
        self.atualizar_lista()

    def excluir(self):
        sel = self.arvore.selection()
        iid = sel[0] if sel else ("a:" + self.atual["id"] if self.atual else "")
        if iid[:2] in ("c:", "v:"):
            self.excluir_curso(iid[2:])
        elif iid.startswith("a:"):
            self.excluir_aula(iid[2:])

    def excluir_aula(self, aid):
        a = self._aula(aid)
        if not a:
            return
        nome = a["tema"].strip() or "Aula sem tema"
        if not messagebox.askyesno(APP_NOME, f"Excluir a aula \"{nome}\"?\nIsso não pode ser desfeito.",
                                   icon="warning"):
            return
        irmas = self._aulas_do_curso(a["curso_id"])
        i = irmas.index(a)
        irmas.remove(a)
        self.dados["aulas"].remove(a)
        if a is self.atual:
            self.atual = None
            prox = irmas[min(i, len(irmas) - 1)] if irmas else self._primeira_aula()
            if prox:
                self.abrir(prox["id"])
            else:
                self._sem_aula()
        else:
            self.atualizar_lista()
        self.salvar()

    def alternar_conclusao(self):
        a = self.atual
        if not a:
            return
        a["concluida"] = not a["concluida"]
        a["concluida_em"] = agora() if a["concluida"] else None
        self._atualizar_conclusao_ui()
        self.atualizar_lista()
        self.salvar()
        self._status("Aula concluída! Parabéns!" if a["concluida"] else "Aula reaberta.")

    def _atualizar_conclusao_ui(self):
        a = self.atual
        if a and a["concluida"]:
            self.banner.configure(text=f"✔  Aula concluída em {fmt(a['concluida_em'])}")
            self.banner.grid()
            self.btn_concluir.configure(text="Reabrir aula", style="TButton")
        else:
            self.banner.grid_remove()
            self.btn_concluir.configure(text="✔  Concluir aula", style="Concluir.TButton")

    # ---------- eventos ----------
    def _ao_editar_tema(self, *_):
        if self.carregando or not self.atual:
            return
        self.atual["tema"] = self.tema.get()
        self._titulo()
        iid = "a:" + self.atual["id"]
        if self.arvore.exists(iid):
            self.arvore.item(iid, text=self._rotulo_aula(self.atual))
        self._agendar()

    def _ao_modificar(self, _):
        if self.text.edit_modified():
            self.text.edit_modified(False)
            if not self.carregando and self.atual:
                self._agendar()

    # ---------- edição ----------
    def _selecao(self):
        try:
            return self.text.index("sel.first"), self.text.index("sel.last")
        except tk.TclError:
            return None

    def marcar(self, nome):
        if not self.atual:
            return
        self.cor_atual = nome
        self._marcar_botao_cor()
        faixa = self._selecao()
        if not faixa:
            self._status(f"Marca-texto {nome.lower()} escolhido. Selecione um trecho para destacar.")
            return
        s, e = faixa
        for n in CORES:
            self.text.tag_remove("hl_" + n, s, e)
        self.text.tag_add("hl_" + nome, s, e)
        self.text.tag_remove("sel", "1.0", "end")
        self.text.mark_set("insert", e)
        self.text.focus_set()
        self._agendar()

    def remover_destaque(self):
        if not self.atual:
            return
        faixa = self._selecao()
        if faixa:
            for n in CORES:
                self.text.tag_remove("hl_" + n, *faixa)
            self.text.tag_remove("sel", "1.0", "end")
        else:
            idx = self.text.index("insert")
            removeu = False
            for n in CORES:
                tag = "hl_" + n
                if tag in self.text.tag_names(idx):
                    r = self.text.tag_prevrange(tag, f"{idx}+1c")
                    if r:
                        self.text.tag_remove(tag, *r)
                        removeu = True
            if not removeu:
                self._status("Selecione um trecho destacado (ou clique dentro dele) para remover o destaque.")
                return
        self._agendar()

    def negrito(self):
        if not self.atual:
            return
        faixa = self._selecao()
        if not faixa:
            self._status("Selecione um trecho para colocar em negrito.")
            return
        s, e = faixa
        if "bold" in self.text.tag_names(s):
            self.text.tag_remove("bold", s, e)
        else:
            self.text.tag_add("bold", s, e)
        self._agendar()

    def exportar(self):
        if not self.atual:
            return
        self._coletar()
        a = self.atual
        curso = self._curso(a["curso_id"])["nome"]
        nome = re.sub(r'[\\/:*?"<>|]', "", a["tema"].strip())[:60] or "aula"
        caminho = filedialog.asksaveasfilename(defaultextension=".txt", initialfile=nome,
                                               filetypes=[("Arquivo de texto", "*.txt")])
        if not caminho:
            return
        texto = a["texto"]
        faixas = sorted((f for t, fs in a["marcas"].items() if t.startswith("hl_") for f in fs),
                        reverse=True)
        for s, e in faixas:
            texto = texto[:s] + "==" + texto[s:e] + "==" + texto[e:]
        situacao = f"Concluída em {fmt(a['concluida_em'])}" if a["concluida"] else "Em andamento"
        cabecalho = (f"Tema: {a['tema'] or '(sem tema)'}\nCurso: {curso}\n"
                     f"Criada em: {fmt(a['criada'])}\nSituação: {situacao}\n")
        if faixas:
            cabecalho += "(Trechos destacados aparecem entre == ==)\n"
        try:
            with open(caminho, "w", encoding="utf-8") as f:
                f.write(cabecalho + "-" * 50 + "\n\n" + texto + "\n")
            self._status(f"Exportado para {caminho}")
        except OSError as e:
            messagebox.showerror(APP_NOME, f"Não foi possível exportar:\n{e}")

    def fechar(self):
        self.salvar()
        self.root.destroy()


def main():
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    root = tk.Tk()
    Caderno(root)
    root.mainloop()


if __name__ == "__main__":
    main()
