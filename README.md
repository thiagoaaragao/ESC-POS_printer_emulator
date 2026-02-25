# ESC/POS Printer Emulator 🖨️

Um emulador de impressora térmica ESC/POS para Windows. Ele escuta conexões TCP na porta **9100**, interpreta comandos ESC/POS e exibe o cupom renderizado como uma imagem na tela — sem precisar de uma impressora física.

---

## Como funciona

1. O script cria um servidor TCP na porta `9100`.
2. O sistema operacional precisa de uma **impressora virtual** apontando para essa porta.
3. Quando um aplicativo imprime nessa impressora, o emulador recebe os dados ESC/POS, renderiza uma imagem PNG do cupom e exibe como um pop-up na tela.
4. Um ícone aparece na bandeja do sistema (system tray) com opções de largura de papel (58mm / 80mm).

---

## Pré-requisitos

- **Python 3.10+**
- **Windows** (necessário para a impressora virtual TCP/IP)

---

## Instalação das dependências

```bash
pip install -r requirements.txt
```

Bibliotecas utilizadas:
| Biblioteca | Uso |
|---|---|
| `Pillow` | Renderização de imagens do cupom |
| `pystray` | Ícone na bandeja do sistema |

---

## Configurando a Impressora Virtual (Windows)

Para que outros programas possam "imprimir" para o emulador, é necessário criar uma impressora virtual que redirecione os dados para `localhost:9100`.

### Passo 1 — Adicionar uma impressora TCP/IP padrão

1. Abra **Configurações** → **Bluetooth e dispositivos** → **Impressoras e scanners**.
2. Clique em **Adicionar uma impressora ou scanner**.
3. Clique em **A impressora que eu quero não está na lista**.
4. Selecione **Adicionar uma impressora usando um endereço TCP/IP ou nome do host** e clique em **Avançar**.
5. Preencha:
   - **Tipo de dispositivo:** Dispositivo TCP/IP padrão
   - **Nome do host ou endereço IP:** `127.0.0.1`
   - **Número da porta:** `9100`
6. Clique em **Avançar**. O Windows tentará detectar o dispositivo (pode falhar, isso é normal, prossiga).
7. Na tela de driver, selecione **Usar o driver existente** ou escolha um driver genérico:
   - Fabricante: **Generic**
   - Impressora: **Generic / Text Only**
8. Dê o nome à impressora, por exemplo: `ESC-POS Emulator`.
9. Clique em **Concluir**.

> **Dica:** Para testar se a impressora está configurada corretamente, primeiro execute o script (`python main.py`) e depois imprima uma página de teste pela impressora virtual.

---

## Rodando o Emulador

Com a impressora virtual criada, execute o script principal:

```bash
python main.py
```

O que acontece ao rodar:
- O servidor TCP inicia na porta **9100**.
- Um ícone aparece na **bandeja do sistema** (próximo ao relógio).
- Quando um cupom é impresso pela impressora virtual, uma janela com a imagem do cupom aparece no canto inferior esquerdo da tela por **5 segundos**.
- As imagens dos cupons são salvas automaticamente no diretório onde o script foi executado, com o formato `print_<timestamp>.png`.

### Opções no ícone da bandeja

Clique com o botão direito no ícone da bandeja para acessar:
- **Paper Width → 80mm** — Largura de papel de 80mm (padrão)
- **Paper Width → 58mm** — Largura de papel de 58mm
- **Exit** — Encerra o emulador

---

## Testando sem uma impressora

Use o script `test_print.py` para enviar um cupom de teste diretamente via socket, sem precisar da impressora virtual:

```bash
python test_print.py
```

---

## Estrutura do projeto

```
ESC-POS_printer_emulator/
├── main.py           # Script principal do emulador
├── test_print.py     # Script para enviar cupom de teste via socket
├── create_icon.py    # Gera o ícone da bandeja do sistema
├── icon.png          # Ícone da bandeja
├── requirements.txt  # Dependências Python
└── README.md         # Este arquivo
```

---

## Configurações

As configurações principais ficam no início do `main.py`:

| Variável | Padrão | Descrição |
|---|---|---|
| `PORT` | `9100` | Porta TCP do servidor |
| `HOST` | `0.0.0.0` | Interface de escuta |
| `DEFAULT_WIDTH_MM` | `80` | Largura padrão do papel em mm |
| `DPI` | `203` | Resolução da impressora simulada |
