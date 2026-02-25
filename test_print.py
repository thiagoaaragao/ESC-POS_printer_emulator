import socket
import time

HOST = '127.0.0.1'
PORT = 9100

def send_test_print():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.connect((HOST, PORT))
            
            # ESC/POS Commands
            ESC = b'\x1b'
            GS = b'\x1d'
            LF = b'\x0a'
            INIT = ESC + b'@'
            ALIGN_LEFT = ESC + b'a\x00'
            ALIGN_CENTER = ESC + b'a\x01'
            ALIGN_RIGHT = ESC + b'a\x02'
            BOLD_ON = ESC + b'E\x01'
            BOLD_OFF = ESC + b'E\x00'
            SIZE_DOUBLE = GS + b'!\x11' # Double Width & Height
            SIZE_NORMAL = GS + b'!\x00'
            
            # Construct Receipt
            data = INIT
            data += ALIGN_CENTER
            data += BOLD_ON + b"Pizza Di Nonna\n" + BOLD_OFF
            data += b"--------------------------------\n"
            data += ALIGN_LEFT
            data += BOLD_ON + b"Pedido #Test\n" + BOLD_OFF
            data += b"--------------------------------\n"
            data += b"\n"
            data += b"Itens:\n"
            data += b"(1) Pizza Calabresa     R$ 45,90\n"
            data += b"  - Bordas com Catupiry R$ 5,00\n"
            data += b"  - Molho Extra         R$ 2,00\n"
            data += b"\n"
            data += ALIGN_RIGHT
            data += b"Subtotal: R$ 52,90\n"
            data += b"Taxa de Entrega: R$ 5,00\n"
            data += BOLD_ON + b"Total: R$ 57,90\n" + BOLD_OFF
            data += ALIGN_CENTER
            data += b"\n"
            data += b"Obrigado pela preferencia!\n"
            data += b"\n\n\n"
            
            s.sendall(data)
            print("Test data sent.")
    except ConnectionRefusedError:
        print("Could not connect. Is the emulator running?")

if __name__ == "__main__":
    send_test_print()
