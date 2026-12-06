# 📚 Caderno de Aulas

Um bloco de notas para Windows feito para quem estuda: organize suas aulas de **cursos, bootcamps e faculdade** em pastas por curso, destaque os trechos importantes com **marca-texto** e acompanhe quantas aulas você já **concluiu**.

![Caderno de Aulas](docs/tela-cursos.png)

## ⬇️ Download

**[Baixar Caderno de Aulas para Windows (.exe)](https://github.com/LucasMontechiari/caderno-de-aulas/releases/latest/download/CadernoDeAulas.exe)**

Não precisa instalar nada, nem ter Python. É só baixar e abrir com dois cliques. O app funciona offline.

> **Aviso do Windows:** como o app não tem assinatura digital paga, na primeira vez o Windows pode mostrar *"O Windows protegeu o computador"*. Clique em **Mais informações → Executar assim mesmo**.

Todas as versões estão na página de [Releases](https://github.com/LucasMontechiari/caderno-de-aulas/releases).

## ✨ Funcionalidades

| | |
|---|---|
| 🗂️ **Cursos com aulas dentro** | Crie um curso (ex.: *Curso de Matemática*) e vá adicionando as aulas dentro dele (ex.: *Aula de raiz quadrada*). Cada curso abre e fecha como uma pasta e mostra quantas aulas já foram concluídas (ex.: **2/3**). |
| 📝 **Tema da aula** | Campo de destaque no topo para o nome da aula, o curso a que ela pertence e a data em que foi criada. |
| ✅ **Concluir aula** | Marca a aula como concluída: aparece uma faixa verde com a data de conclusão e um ✔ na lista. Dá para reabrir depois. |
| 🖍️ **Marca-texto** | Selecione um trecho e escolha uma das 4 cores: amarelo, verde, rosa ou azul. "Remover destaque" apaga o destaque do trecho selecionado (ou de onde está o cursor). |
| **B** **Negrito** | Para termos e títulos importantes. |
| 📊 **Progresso** | Barra mostrando quantas aulas você já concluiu no total, além do contador de cada curso. |
| 🔎 **Busca e filtro** | Procure por curso, tema ou conteúdo, e filtre por *Todas*, *Em andamento* ou *Concluídas*. |
| ↔️ **Aba minimizável** | A aba "Meus cursos" pode ser recolhida para dar mais espaço às anotações, ou alargada arrastando a divisória. O app lembra como você deixou. |
| 💾 **Salvamento automático** | Tudo é salvo sozinho enquanto você digita. Não existe botão "salvar" para esquecer. |
| 📤 **Exportar** | Salve qualquer aula como `.txt` (os trechos destacados aparecem entre `==assim==`). |

Com a aba minimizada, sobram só os botões para abrir a lista, criar uma aula nova e o contador de aulas concluídas:

![Aba minimizada](docs/tela-fechada.png)

## 🧭 Como usar

1. Clique em **+ Novo curso** e digite o nome do curso.
2. Com o curso selecionado, clique em **+ Nova aula** (ou em *"+ adicionar a primeira aula"*, logo abaixo do curso).
3. Escreva o **tema** no campo grande do topo e faça suas anotações na área de texto.
4. Para destacar, **selecione o trecho** e clique numa **cor do marca-texto**.
5. Terminou a aula? Clique em **✔ Concluir aula**.

**Dicas:**
- Clique com o **botão direito** num curso para criar uma aula nele, renomear ou excluir o curso.
- Clique com o **botão direito** numa aula para concluir/reabrir, criar outra aula no mesmo curso ou excluir.
- Criou a aula no curso errado? Troque o campo **Curso** no topo da aula e ela muda de pasta.

## ⌨️ Atalhos

| Atalho | Ação |
|---|---|
| `Ctrl + Shift + N` | Novo curso |
| `Ctrl + N` | Nova aula no curso selecionado |
| `Ctrl + 1` … `Ctrl + 4` | Destacar com amarelo, verde, rosa ou azul |
| `Ctrl + M` | Destacar com a última cor usada |
| `Ctrl + B` | Negrito |
| `Ctrl + Enter` | Concluir / reabrir a aula |
| `Ctrl + L` | Minimizar / mostrar a aba "Meus cursos" |
| `F2` (na lista) | Renomear o curso selecionado |
| `Delete` (na lista) | Excluir a aula ou o curso selecionado |
| `Ctrl + S` | Salvar agora (opcional, já salva sozinho) |
| `Ctrl + Z` / `Ctrl + Y` | Desfazer / refazer texto |

## 💾 Onde ficam minhas anotações?

Num arquivo separado do programa, na sua pasta de usuário:

```
%APPDATA%\CadernoDeAulas\aulas.json
```

Ou seja, você pode atualizar ou mover o `.exe` sem perder nada. Para fazer **backup** ou levar as anotações para outro PC, copie esse arquivo.

### Atualizando da versão 1.0

Na primeira vez que você abrir a versão 1.1, as aulas antigas são organizadas automaticamente em cursos, usando o nome que estava no campo "Curso / disciplina" de cada aula. Aulas sem curso vão para a pasta **"Sem curso"**, que você pode renomear. Antes disso, o app guarda uma cópia do arquivo antigo em `aulas.backup-v1.json`, na mesma pasta.

## 🛠️ Para desenvolvedores

O app é um único arquivo Python ([`caderno_de_aulas.py`](caderno_de_aulas.py)) que usa só a biblioteca padrão (interface em **Tkinter**).

**Rodar pelo código-fonte** (Python 3.10 ou mais novo):

```powershell
python caderno_de_aulas.py
```

**Gerar o `.exe`:**

```powershell
pip install pyinstaller
pyinstaller --onefile --windowed --name CadernoDeAulas caderno_de_aulas.py
```

O executável fica na pasta `dist/`.

**Como funciona por dentro:**
- Os dados ficam num JSON com uma lista de `cursos` e uma de `aulas`. Cada aula aponta para o seu curso (`curso_id`) e guarda tema, datas, situação (concluída ou não), texto e a posição de cada destaque e negrito, salva como intervalos de caracteres.
- Cada aula também guarda o nome do curso em texto, para que o arquivo continue abrindo na versão 1.0.
- A lista lateral é um `ttk.Treeview`: os cursos são os itens principais e as aulas ficam dentro deles.
- O salvamento é automático: espera ~0,8 s depois da última edição e grava num arquivo temporário antes de substituir o original, para não corromper os dados se o PC desligar no meio.

## ⚠️ Limitações conhecidas

- Emojis digitados nas anotações aparecem como quadradinhos (limitação do Tkinter no Windows).
- Feito e testado para Windows.
