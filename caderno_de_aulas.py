"""Caderno de Aulas - bloco de notas para aulas de cursos, bootcamps e faculdade."""
import datetime as dt
import json
import os
import re
import uuid
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

APP_NOME = "Caderno de Aulas"
PASTA_DADOS = os.environ.get("CADERNO_DADOS") or os.path.join(
    os.environ.get("APPDATA", os.path.expanduser("~")), "CadernoDeAulas")
ARQUIVO = os.path.join(PASTA_DADOS, "aulas.json")

CORES = {"Amarelo": "#fff176", "Verde": "#b9f6ca", "Rosa": "#f8bbd0", "Azul": "#b3e5fc"}
FILTROS = ("Todas", "Em andamento", "Concluídas")

FUNDO = "#ffffff"
LATERAL = "#eef0f4"
BORDA = "#d0d4dc"
AZUL = "#3d6ee0"
VERDE = "#2e7d32"
FONTE = "Segoe UI"


def agora():
    return dt.datetime.now().isoformat(timespec="minutes")


def fmt(iso):
    return dt.datetime.fromisoformat(iso).strftime("%d/%m/%Y %H:%M") if iso else ""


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
        self.atual = None
        self.cor_atual = "Amarelo"
        self._job = None
        self.carregando = False
        self.ids_visiveis = []
        self.dados = self._carregar()
        self._estilos()
        self._montar()
        self._atalhos()
        self.alternar_lateral(self.dados.get("lateral_recolhida", False), salvar=False)
        if self.dados["aulas"]:
            self.abrir(self.dados["aulas"][0]["id"])
        else:
            self.nova_aula(focar=False)
        root.protocol("WM_DELETE_WINDOW", self.fechar)

    # ---------- dados ----------
    def _carregar(self):
        try:
            with open(ARQUIVO, encoding="utf-8") as f:
                dados = json.load(f)
            dados.setdefault("aulas", [])
            return dados
        except FileNotFoundError:
            return {"aulas": []}
        except (json.JSONDecodeError, OSError):
            try:
                os.replace(ARQUIVO, ARQUIVO + ".corrompido")
            except OSError:
                pass
            messagebox.showwarning(APP_NOME, "O arquivo de anotações estava danificado. "
                                   "Uma cópia foi guardada como 'aulas.json.corrompido'.")
            return {"aulas": []}

    def salvar(self, *_):
        if self._job:
            self.root.after_cancel(self._job)
            self._job = None
        self._coletar()
        try:
            os.makedirs(PASTA_DADOS, exist_ok=True)
            tmp = ARQUIVO + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.dados, f, ensure_ascii=False, indent=2)
            os.replace(tmp, ARQUIVO)
            self._status(f"Salvo às {dt.datetime.now():%H:%M:%S}")
        except OSError as e:
            self._status(f"Erro ao salvar: {e}")

    def _agendar(self):
        if self._job:
            self.root.after_cancel(self._job)
        self._job = self.root.after(800, self.salvar)
        self._status("Editando…")

    def _aula(self, id_):
        return next((a for a in self.dados["aulas"] if a["id"] == id_), None)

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
        st.configure("Data.TLabel", foreground="#8a8f99")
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

    def _montar(self):
        r = self.root
        escala = r.winfo_fpixels("1i") / 96
        r.title(APP_NOME)
        r.geometry(f"{int(1150 * escala)}x{int(720 * escala)}")
        r.minsize(int(820 * escala), int(500 * escala))
        r.configure(bg=FUNDO)
        r.columnconfigure(1, weight=1)
        r.rowconfigure(0, weight=1)

        # --- barra lateral ---
        lat = ttk.Frame(r, style="Lateral.TFrame", padding=12)
        lat.grid(row=0, column=0, sticky="ns")
        lat.columnconfigure(0, weight=1)
        lat.rowconfigure(5, weight=1)
        self.lat = lat
        topo = ttk.Frame(lat, style="Lateral.TFrame")
        topo.grid(row=0, sticky="ew", pady=(0, 10))
        topo.columnconfigure(0, weight=1)
        ttk.Label(topo, text="Minhas aulas", style="Titulo.TLabel").grid(row=0, column=0, sticky="w")
        b = ttk.Button(topo, text="«", width=3, style="Seta.TButton", command=self.alternar_lateral)
        b.grid(row=0, column=1, sticky="e")
        Dica(b, "Minimizar a aba (Ctrl+L)")

        # --- aba minimizada (faixa estreita) ---
        self.faixa = ttk.Frame(r, style="Lateral.TFrame", padding=(6, 12))
        self.faixa.grid(row=0, column=0, sticky="ns")
        b = ttk.Button(self.faixa, text="»", width=3, style="Seta.TButton", command=self.alternar_lateral)
        b.pack(side="top")
        Dica(b, "Mostrar Minhas aulas (Ctrl+L)")
        b = ttk.Button(self.faixa, text="+", width=3, style="Azul.TButton", command=self.nova_aula)
        b.pack(side="top", pady=8)
        Dica(b, "Nova aula (Ctrl+N)")
        self.lbl_faixa = ttk.Label(self.faixa, style="Lateral.TLabel", foreground=VERDE,
                                   font=(FONTE, 9, "bold"))
        self.lbl_faixa.pack(side="top")
        Dica(self.lbl_faixa, "Aulas concluídas / total")
        self.faixa.grid_remove()
        ttk.Button(lat, text="+  Nova aula", style="Azul.TButton",
                   command=self.nova_aula).grid(row=1, sticky="ew")
        ttk.Label(lat, text="Buscar", style="Lateral.TLabel").grid(row=2, sticky="w", pady=(12, 2))
        self.busca = tk.StringVar()
        self.busca.trace_add("write", lambda *_: self.atualizar_lista())
        ttk.Entry(lat, textvariable=self.busca).grid(row=3, sticky="ew")
        self.filtro = tk.StringVar(value=FILTROS[0])
        cb = ttk.Combobox(lat, textvariable=self.filtro, values=FILTROS, state="readonly")
        cb.grid(row=4, sticky="ew", pady=8)
        cb.bind("<<ComboboxSelected>>", lambda e: (cb.selection_clear(), self.atualizar_lista()))

        caixa = ttk.Frame(lat, style="Lateral.TFrame")
        caixa.grid(row=5, sticky="nsew")
        caixa.rowconfigure(0, weight=1)
        caixa.columnconfigure(0, weight=1)
        self.lista = tk.Listbox(caixa, width=32, activestyle="none", font=(FONTE, 10),
                                relief="flat", bd=0, highlightthickness=1,
                                highlightbackground=BORDA, highlightcolor=BORDA,
                                selectbackground=AZUL, selectforeground="white",
                                exportselection=False)
        sb = ttk.Scrollbar(caixa, command=self.lista.yview)
        self.lista.configure(yscrollcommand=sb.set)
        self.lista.grid(row=0, column=0, sticky="nsew")
        sb.grid(row=0, column=1, sticky="ns")
        self.lista.bind("<<ListboxSelect>>", self._ao_selecionar)

        self.lbl_prog = ttk.Label(lat, style="Lateral.TLabel")
        self.lbl_prog.grid(row=6, sticky="w", pady=(12, 3))
        self.prog = ttk.Progressbar(lat, mode="determinate")
        self.prog.grid(row=7, sticky="ew")
        ttk.Button(lat, text="Excluir aula", command=self.excluir).grid(row=8, sticky="ew", pady=(12, 0))

        # --- área principal ---
        main = ttk.Frame(r, padding=(20, 14))
        main.grid(row=0, column=1, sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.rowconfigure(5, weight=1)

        ttk.Label(main, text="TEMA DA AULA", style="Rotulo.TLabel").grid(row=0, sticky="w")
        self.tema = tk.StringVar()
        self.tema.trace_add("write", self._ao_editar_tema)
        self.ent_tema = ttk.Entry(main, textvariable=self.tema, font=(FONTE, 17, "bold"))
        self.ent_tema.grid(row=1, sticky="ew", pady=(2, 8))

        linha = ttk.Frame(main)
        linha.grid(row=2, sticky="ew")
        linha.columnconfigure(1, weight=1)
        ttk.Label(linha, text="Curso / disciplina:").grid(row=0, column=0, padx=(0, 6))
        self.curso = tk.StringVar()
        self.curso.trace_add("write", self._ao_editar_curso)
        ttk.Entry(linha, textvariable=self.curso).grid(row=0, column=1, sticky="ew")
        self.lbl_data = ttk.Label(linha, style="Data.TLabel")
        self.lbl_data.grid(row=0, column=2, padx=(14, 0))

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
        b = ttk.Button(barra, text="Remover destaque", command=self.remover_destaque)
        b.pack(side="left", padx=(8, 0))
        Dica(b, "Remove o destaque do trecho selecionado (ou do trecho onde está o cursor)")
        ttk.Separator(barra, orient="vertical").pack(side="left", fill="y", padx=12)
        b = ttk.Button(barra, text="Negrito", command=self.negrito)
        b.pack(side="left")
        Dica(b, "Negrito (Ctrl+B)")
        b = ttk.Button(barra, text="Exportar .txt", command=self.exportar)
        b.pack(side="right")
        Dica(b, "Salvar uma cópia desta aula como arquivo de texto")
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
        self.text.tag_raise("sel")
        self.text.bind("<<Modified>>", self._ao_modificar)

        self.status = ttk.Label(main, style="Status.TLabel",
                                text="Dica: selecione um trecho e clique numa cor do marca-texto para destacar.")
        self.status.grid(row=6, sticky="w", pady=(6, 0))

    def _atalhos(self):
        def ligar(seqs, fn):
            h = lambda e: (fn(), "break")[1]
            for s in seqs:
                self.root.bind_all(s, h)
                self.text.bind(s, h)
        ligar(("<Control-n>", "<Control-N>"), self.nova_aula)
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
        tema = self.atual["tema"].strip() if self.atual else ""
        self.root.title(f"{tema or 'Aula sem tema'} — {APP_NOME}")

    def _marcar_botao_cor(self):
        for nome, b in self.botoes_cor.items():
            sel = nome == self.cor_atual
            b.configure(relief="sunken" if sel else "raised", bd=2 if sel else 1)

    # ---------- aulas ----------
    def nova_aula(self, focar=True):
        self._coletar()
        aula = {"id": uuid.uuid4().hex, "tema": "", "curso": self.atual["curso"] if self.atual else "",
                "criada": agora(), "concluida": False, "concluida_em": None, "texto": "", "marcas": {}}
        self.dados["aulas"].insert(0, aula)
        if self.filtro.get() == "Concluídas":
            self.filtro.set(FILTROS[0])
        self.busca.set("")
        self.abrir(aula["id"])
        self.salvar()
        if focar:
            self.ent_tema.focus_set()

    def abrir(self, id_):
        if self.atual and self.atual["id"] == id_:
            return
        self._coletar()
        aula = self._aula(id_)
        self.atual = aula
        self.carregando = True
        self.tema.set(aula["tema"])
        self.curso.set(aula["curso"])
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

    def excluir(self):
        if not self.atual:
            return
        nome = self.atual["tema"].strip() or "Aula sem tema"
        if not messagebox.askyesno(APP_NOME, f"Excluir a aula \"{nome}\"?\nIsso não pode ser desfeito."):
            return
        aulas = self.dados["aulas"]
        i = aulas.index(self.atual)
        aulas.pop(i)
        self.atual = None
        if aulas:
            self.abrir(aulas[min(i, len(aulas) - 1)]["id"])
            self.salvar()
        else:
            self.nova_aula()

    def atualizar_lista(self):
        termo = self.busca.get().strip().lower()
        filtro = self.filtro.get()
        self.lista.delete(0, "end")
        self.ids_visiveis = []
        for a in self.dados["aulas"]:
            if filtro == "Em andamento" and a["concluida"]:
                continue
            if filtro == "Concluídas" and not a["concluida"]:
                continue
            if termo:
                texto = self.text.get("1.0", "end-1c") if a is self.atual else a["texto"]
                if termo not in f"{a['tema']} {a['curso']} {texto}".lower():
                    continue
            rotulo = ("✔  " if a["concluida"] else "○  ") + (a["tema"].strip() or "(aula sem tema)")
            self.lista.insert("end", rotulo)
            i = self.lista.size() - 1
            if a["concluida"]:
                self.lista.itemconfigure(i, fg=VERDE, selectforeground="white")
            if a is self.atual:
                self.lista.selection_set(i)
                self.lista.see(i)
            self.ids_visiveis.append(a["id"])
        total = len(self.dados["aulas"])
        feitas = sum(a["concluida"] for a in self.dados["aulas"])
        self.lbl_prog.configure(text=f"{feitas} de {total} aula(s) concluída(s)")
        self.prog.configure(maximum=max(total, 1), value=feitas)
        self.lbl_faixa.configure(text=f"{feitas}/{total}")

    def alternar_lateral(self, recolher=None, salvar=True):
        """Minimiza ou mostra a aba 'Minhas aulas'."""
        if recolher is None:
            recolher = not self.dados.get("lateral_recolhida", False)
        self.dados["lateral_recolhida"] = recolher
        if recolher:
            self.lat.grid_remove()
            self.faixa.grid()
        else:
            self.faixa.grid_remove()
            self.lat.grid()
        if salvar:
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
    def _ao_selecionar(self, _):
        sel = self.lista.curselection()
        if sel:
            self.abrir(self.ids_visiveis[sel[0]])

    def _ao_editar_tema(self, *_):
        if self.carregando or not self.atual:
            return
        self.atual["tema"] = self.tema.get()
        self._titulo()
        self.atualizar_lista()
        self._agendar()

    def _ao_editar_curso(self, *_):
        if self.carregando or not self.atual:
            return
        self.atual["curso"] = self.curso.get()
        self._agendar()

    def _ao_modificar(self, _):
        if self.text.edit_modified():
            self.text.edit_modified(False)
            if not self.carregando:
                self._agendar()

    # ---------- edição ----------
    def _selecao(self):
        try:
            return self.text.index("sel.first"), self.text.index("sel.last")
        except tk.TclError:
            return None

    def marcar(self, nome):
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
        cabecalho = (f"Tema: {a['tema'] or '(sem tema)'}\nCurso: {a['curso'] or '-'}\n"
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
