from PIL import Image, ImageDraw

def create_icon():
    image = Image.new('RGB', (64, 64), color = (73, 109, 137))
    d = ImageDraw.Draw(image)
    d.text((10,10), "P", fill=(255,255,0))
    image.save('icon.png')

if __name__ == "__main__":
    create_icon()
