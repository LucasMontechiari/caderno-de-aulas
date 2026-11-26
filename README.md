# 📚 Caderno de Aulas

Um bloco de notas para Windows feito para quem estuda: anote suas aulas de **cursos, bootcamps e faculdade**, destaque os trechos importantes com **marca-texto** e acompanhe quantas aulas você já **concluiu**.

![Caderno de Aulas](docs/tela-aberta.png)

## ⬇️ Download

**[Baixar Caderno de Aulas para Windows (.exe)](https://github.com/LucasMontechiari/caderno-de-aulas/releases/latest/download/CadernoDeAulas.exe)**

Não precisa instalar nada, nem ter Python. É só baixar e abrir com dois cliques. O app funciona offline.

> **Aviso do Windows:** como o app não tem assinatura digital paga, na primeira vez o Windows pode mostrar *"O Windows protegeu o computador"*. Clique em **Mais informações → Executar assim mesmo**.

Todas as versões estão na página de [Releases](https://github.com/LucasMontechiari/caderno-de-aulas/releases).

## ✨ Funcionalidades

| | |
|---|---|
| 📝 **Tema da aula** | Campo de destaque no topo para o nome da aula, mais o curso/disciplina e a data em que foi criada. |
| ✅ **Concluir aula** | Marca a aula como concluída: aparece uma faixa verde com a data de conclusão e um ✔ na lista. Dá para reabrir depois. |
| 🖍️ **Marca-texto** | Selecione um trecho e escolha uma das 4 cores: amarelo, verde, rosa ou azul. "Remover destaque" apaga o destaque do trecho selecionado (ou de onde está o cursor). |
| **B** **Negrito** | Para termos e títulos importantes. |
| 📊 **Progresso** | Barra mostrando quantas aulas você já concluiu do total. |
| 🔎 **Busca e filtro** | Procure por tema, curso ou conteúdo, e filtre por *Todas*, *Em andamento* ou *Concluídas*. |
| ↔️ **Aba minimizável** | A aba "Minhas aulas" pode ser recolhida para dar mais espaço às anotações. O app lembra como você deixou. |
| 💾 **Salvamento automático** | Tudo é salvo sozinho enquanto você digita. Não existe botão "salvar" para esquecer. |
| 📤 **Exportar** | Salve qualquer aula como `.txt` (os trechos destacados aparecem entre `==assim==`). |

Com a aba minimizada, sobram só os botões para abrir a lista, criar uma aula nova e o contador de aulas concluídas:

![Aba minimizada](docs/tela-fechada.png)

## ⌨️ Atalhos

| Atalho | Ação |
|---|---|
| `Ctrl + N` | Nova aula |
| `Ctrl + 1` … `Ctrl + 4` | Destacar com amarelo, verde, rosa ou azul |
| `Ctrl + M` | Destacar com a última cor usada |
| `Ctrl + B` | Negrito |
| `Ctrl + Enter` | Concluir / reabrir a aula |
| `Ctrl + L` | Minimizar / mostrar a aba "Minhas aulas" |
| `Ctrl + S` | Salvar agora (opcional, já salva sozinho) |
| `Ctrl + Z` / `Ctrl + Y` | Desfazer / refazer texto |

## 🧭 Como usar

1. Clique em **+ Nova aula** e escreva o **tema** no campo grande do topo.
2. Preencha o **curso/disciplina**. As próximas aulas já vêm com o mesmo curso preenchido.
3. Faça suas anotações na área de texto.
4. Para destacar, **selecione o trecho** e clique numa **cor do marca-texto**.
5. Terminou a aula? Clique em **✔ Concluir aula**.

## 💾 Onde ficam minhas anotações?

Num arquivo separado do programa, na sua pasta de usuário:

```
%APPDATA%\CadernoDeAulas\aulas.json
```

Ou seja, você pode atualizar ou mover o `.exe` sem perder nada. Para fazer **backup** ou levar as anotações para outro PC, copie esse arquivo.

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
- Cada aula é guardada em JSON com tema, curso, datas, situação (concluída ou não), texto e a posição de cada destaque e negrito, salva como intervalos de caracteres.
- O salvamento é automático: espera ~0,8 s depois da última edição e grava num arquivo temporário antes de substituir o original, para não corromper os dados se o PC desligar no meio.

## ⚠️ Limitações conhecidas

- Emojis digitados nas anotações aparecem como quadradinhos (limitação do Tkinter no Windows).
- Feito e testado para Windows.
