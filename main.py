import socket
import threading
import time
import os
import queue
import tkinter as tk
from PIL import Image, ImageDraw, ImageFont, ImageTk
import pystray
from pystray import MenuItem as item

# Configuration
PORT = 9100
HOST = '0.0.0.0'
DEFAULT_WIDTH_MM = 80
DPI = 203  # Standard for thermal printers
DOTS_PER_MM = 8

# Globals
current_width_mm = DEFAULT_WIDTH_MM
image_queue = queue.Queue()
running = True

def get_pixel_width(mm):
    return int(mm * DOTS_PER_MM)

class EscPosParser:
    def __init__(self):
        self.buffer = b""
        self.reset()

    def reset(self):
        self.align = 'left'
        self.bold = False
        self.size = 1
        self.font = 'A'
        self.underline = False
        self.invert = False

    def parse(self, data):
        """
        Parses raw bytes into a list of printable items.
        Returns a list of dicts: {'type': 'text'|'cmd', 'content': ..., 'style': ...}
        """
        items = []
        i = 0
        length = len(data)
        
        while i < length:
            byte = data[i]
            
            # -- Control Characters --
            if byte == 0x0A: # LF (Print and line feed)
                items.append({'type': 'cmd', 'name': 'LF'})
                i += 1
                continue
            
            elif byte == 0x0D: # CR (Carriage Return) - usually ignored in ESC/POS or treated same as LF
                i += 1
                continue
                
            elif byte == 0x1B: # ESC
                if i + 1 >= length: break # Incomplete command
                cmd = data[i+1]
                
                if cmd == 0x40: # @ Initialize
                    self.reset()
                    i += 2
                
                elif cmd == 0x61: # a n (Align)
                    if i + 2 >= length: break
                    n = data[i+2]
                    self.align = 'center' if n == 1 or n == 49 else 'right' if n == 2 or n == 50 else 'left'
                    i += 3
                
                elif cmd == 0x21: # ! n (Select print mode)
                    if i + 2 >= length: break
                    n = data[i+2]
                    # Bit 0: Font B (vs A)
                    # Bit 3: Emphasized (Bold)
                    # Bit 4: Double Height
                    # Bit 5: Double Width
                    # Bit 7: Underline
                    self.font = 'B' if (n & 0x01) else 'A'
                    self.bold = bool(n & 0x08)
                    self.size = 2 if (n & 0x10) or (n & 0x20) else 1
                    self.underline = bool(n & 0x80)
                    i += 3
                    
                elif cmd == 0x45: # E n (Turn emphasized mode on/off)
                    if i + 2 >= length: break
                    n = data[i+2]
                    self.bold = bool(n)
                    i += 3
                    
                elif cmd == 0x2D: # - n (Turn underline mode on/off)
                    if i + 2 >= length: break
                    n = data[i+2]
                    self.underline = bool(n)
                    i += 3
                    
                else:
                    # Unknown ESC command. To avoid getting stuck or eating valid text,
                    # we'll just skip the ESC and treat the rest as text for now.
                    # Ideally we should know length of all commands.
                    # For safety, let's just skip ESC and 1 char.
                    i += 2
            
            elif byte == 0x1D: # GS
                if i + 1 >= length: break
                cmd = data[i+1]
                
                if cmd == 0x21: # ! n (Select character size)
                    if i + 2 >= length: break
                    n = data[i+2]
                    # Width: bits 4-7, Height: bits 0-3
                    # We'll just look at simpler sizing for now
                    h = (n & 0x0F)
                    w = (n >> 4)
                    self.size = 2 if (h >= 1 or w >= 1) else 1
                    i += 3
                
                elif cmd == 0x42: # B n (Turn white/black reverse print mode on/off)
                     if i + 2 >= length: break
                     n = data[i+2]
                     self.invert = bool(n)
                     i += 3
                     
                else:
                    i += 2
            
            else:
                # Text
                # Collect until next control char
                start = i
                while i < length:
                    b = data[i]
                    if b == 0x0A or b == 0x0D or b == 0x1B or b == 0x1D:
                        break
                    i += 1
                
                text_bytes = data[start:i]
                # Decode
                try:
                    text_content = text_bytes.decode('latin-1', errors='replace') # Latin-1 covers most receipt printers
                except:
                    text_content = text_bytes.decode('utf-8', errors='replace')
                    
                items.append({
                    'type': 'text',
                    'content': text_content,
                    'style': {
                        'align': self.align,
                        'bold': self.bold,
                        'size': self.size,
                        'font': self.font,
                        'underline': self.underline,
                        'invert': self.invert
                    }
                })
        
        return items

def render_items_to_image(items, width_mm):
    pixel_width = get_pixel_width(width_mm)
    
    # Fonts - Try to load Consolas or Courier New
    def get_font(size, bold):
        fontsize = 24 * size
        try:
            # On Windows, fonts are typically in C:\Windows\Fonts but PIL loads by name often
            # We want a monospaced font
            if bold:
                return ImageFont.truetype("courbd.ttf", fontsize) # Courier New Bold
            else:
                return ImageFont.truetype("cour.ttf", fontsize) # Courier New
        except IOError:
            try:
                if bold:
                     return ImageFont.truetype("consola.ttf", fontsize) # Consolas (often default mono on Win)
                else:
                     return ImageFont.truetype("consola.ttf", fontsize)
            except IOError:
                return ImageFont.load_default()

    # Pre-calculate layout
    lines_to_draw = [] # List of (y, text, font, align, invert)
    
    current_y = 10
    
    # We need to process line by line to handle alignment
    # Group items by line blocks (separated by LF)
    
    line_buffer = []
    
    formatted_lines = []
    
    current_line_items = []
    
    for item in items:
        if item['type'] == 'cmd' and item['name'] == 'LF':
            formatted_lines.append(current_line_items)
            current_line_items = []
        elif item['type'] == 'text':
            current_line_items.append(item)
            
    if current_line_items:
        formatted_lines.append(current_line_items)
        
    # Render
    # Calculate total height first? Or grow image?
    # Growing image is expensive. Let's estimate.
    estimated_height = len(formatted_lines) * 40 + 100
    if estimated_height < 200: estimated_height = 200
    
    image = Image.new('RGB', (pixel_width, estimated_height), color=(255, 255, 255))
    draw = ImageDraw.Draw(image)
    
    y = 10
    
    for line_items in formatted_lines:
        # Determine max height in this line
        max_line_h = 0
        # Determine alignment of the line provided by the LAST item? 
        # Usually ESC/POS alignment applies to the whole line or paragraph.
        # We'll use the alignment of the first item for the whole line for simplicity
        
        align = 'left'
        if line_items:
            align = line_items[0]['style']['align']
            
        # First pass: calculate dimensions
        full_line_text = ""
        chunks = []
        
        for item in line_items:
            content = item['content']
            style = item['style']
            font = get_font(style['size'], style['bold'])
            bbox = draw.textbbox((0, 0), content, font=font)
            w = bbox[2] - bbox[0]
            h = bbox[3] - bbox[1]
            if h > max_line_h: max_line_h = h
            chunks.append({'text': content, 'font': font, 'w': w, 'h': h, 'style': style})
        
        if max_line_h < 20: max_line_h = 24 # Min Line Height
        
        # Calculate X start based on alignment
        total_w = sum(c['w'] for c in chunks)
        
        if align == 'center':
            current_x = (pixel_width - total_w) // 2
        elif align == 'right':
            current_x = pixel_width - total_w - 10
        else:
            current_x = 10
            
        # Draw chunks
        for chunk in chunks:
            # Draw
            draw.text((current_x, y), chunk['text'], font=chunk['font'], fill=(0, 0, 0))
            current_x += chunk['w']
            
        y += int(max_line_h * 1.2) # Line spacing
        
    # Crop to actual content
    image = image.crop((0, 0, pixel_width, y + 20))
    
    return image

def handle_client(conn, addr):
    global running
    print(f"Connection from {addr}")
    data_buffer = b""
    conn.settimeout(2.0)
    
    try:
        while running:
            try:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                data_buffer += chunk
            except socket.timeout:
                break
    except Exception as e:
        print(f"Error receiving data: {e}")
    finally:
        conn.close()

    if data_buffer:
        try:
            print(f"Received print job ({len(data_buffer)} bytes)")
            
            parser = EscPosParser()
            items = parser.parse(data_buffer)
            
            image = render_items_to_image(items, current_width_mm)
            
            filename = f"print_{int(time.time())}.png"
            filepath = os.path.abspath(filename)
            image.save(filepath)
            print(f"Saved to {filepath}")
            
            image_queue.put(filepath)
            
        except Exception as e:
            print(f"Error processing print job: {e}")
            import traceback
            traceback.print_exc()

def server_loop():
    global running
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    try:
        s.bind((HOST, PORT))
    except OSError as e:
        print(f"Error binding to {HOST}:{PORT}: {e}")
        print("Is the emulator already running? Please close other instances.")
        # running = False # Don't stop main thread, just this one
        return

    s.listen(5)
    print(f"Listening on {HOST}:{PORT}")
    
    s.settimeout(1.0)
    
    while running:
        try:
            conn, addr = s.accept()
            threading.Thread(target=handle_client, args=(conn, addr)).start()
        except socket.timeout:
            continue
        except Exception as e:
             if running:
                print(f"Server error: {e}")
             break
    s.close()

# --- Overlay GUI ---
class OverlayManager:
    def __init__(self, root):
        self.root = root
        self.root.withdraw() # Hide main window
        self.check_queue()

    def check_queue(self):
        try:
            image_path = image_queue.get_nowait()
            self.show_overlay(image_path)
        except queue.Empty:
            pass
        
        self.root.after(500, self.check_queue)

    def show_overlay(self, image_path):
        top = tk.Toplevel(self.root)
        top.overrideredirect(True) # Frameless
        top.attributes('-topmost', True)
        
        # Load Image
        try:
            pil_image = Image.open(image_path)
            # Resize for thumbnail if too big
            max_height = 400 # Increased slightly
            if pil_image.height > max_height:
                ratio = max_height / pil_image.height
                new_width = int(pil_image.width * ratio)
                pil_image = pil_image.resize((new_width, max_height), Image.Resampling.LANCZOS)
            
            tk_image = ImageTk.PhotoImage(pil_image)
            
            label = tk.Label(top, image=tk_image, bg='white', borderwidth=2, relief="solid")
            label.image = tk_image # Keep reference
            label.pack()
            
            # Position bottom-left
            screen_height = self.root.winfo_screenheight()
            
            window_height = pil_image.height + 4
            window_width = pil_image.width + 4
            
            x = 20
            y = screen_height - window_height - 60 
            
            top.geometry(f"{window_width}x{window_height}+{x}+{y}")
            
            # Close after 5 seconds
            top.after(5000, top.destroy)
            
        except Exception as e:
            print(f"Error showing overlay: {e}")
            top.destroy()

# --- System Tray ---
def set_width(width):
    global current_width_mm
    current_width_mm = width

def quit_app(icon, item):
    global running
    running = False
    icon.stop()
    # Stop tkinter
    root.quit()

def setup_tray():
    image = Image.open("icon.png")
    menu = pystray.Menu(
        item('Paper Width', pystray.Menu(
            item('80mm', lambda: set_width(80), checked=lambda i: current_width_mm == 80),
            item('58mm', lambda: set_width(58), checked=lambda i: current_width_mm == 58)
        )),
        item('Exit', quit_app)
    )
    icon = pystray.Icon("VirtualESCPOS", image, "Virtual ESC/POS", menu)
    icon.run()

# --- Main ---
if __name__ == "__main__":
    # Create icon if not exists
    if not os.path.exists("icon.png"):
        from PIL import Image, ImageDraw
        img = Image.new('RGB', (64, 64), color = (73, 109, 137))
        d = ImageDraw.Draw(img)
        d.text((10,10), "P", fill=(255,255,0))
        img.save('icon.png')

    threading.Thread(target=server_loop).start()
    
    # Tray needs to run in a way that doesn't block tkinter? 
    # Usually pystray.run() blocks.
    threading.Thread(target=setup_tray).start()
    
    # Tkinter Main Loop
    root = tk.Tk()
    app = OverlayManager(root)
    root.mainloop()
    
    running = False
