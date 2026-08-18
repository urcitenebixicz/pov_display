from PIL import Image
import numpy as np
import math

# Ledky cisluji nasledovne:
# 7 6 5 4 3 2 1 x 8 9 10 11 12 13 14

NUM_LEDS = 7 # pocet ledek na jedne strane ramena, takze realne je 2x7 ledek na celem ramene
NUM_ANGLES = 30 #musi byt delitelne 2, jinak mi nebude fungovat soumernost a bude nutne to prepsat

IN_FILENAME = "led\\leddisplay_arduino\\vzor.png"
OUT_FILENAME = "led\\leddisplay_arduino\\out.png"    

im = Image.open(IN_FILENAME)
cr = im.crop((0,0,min(im.width,im.height),min(im.width,im.height)))
cr = cr.convert('RGB')
#cr.show()
print(f'File {IN_FILENAME} loaded')

class ComputationPixel:
    r = 0
    g = 0
    b = 0
    cnt = 0

    def addRGB(self, r, g, b):
        self.r = self.r + r
        self.g = self.g + g
        self.b = self.b + b
        self.cnt = self.cnt+1

    def getComputed(self):
        if (self.cnt == 0):
            return (0,0,0)
        else:
            return (math.floor(self.r/self.cnt), math.floor(self.g/self.cnt), math.floor(self.b/self.cnt))

ComputationPixel
cmp = [[ComputationPixel() for j in range(NUM_ANGLES)] for i in range(NUM_LEDS*2)]
#out = Image.new('I', (), 0xffffff)

led_dst = cr.width/ NUM_LEDS /2 # vzdalenost mezi 2 ledkami 
#print("led_dst", led_dst)

for x in range(cr.width):
    for y in range(cr.height):
        angle = 0
        xx = x-math.floor(cr.width/2)
        yy = y-math.floor(cr.height/2)
        if ((xx > 0 ) and (yy <= 0)):
            angle = math.atan(-yy/xx);
        if ((xx <= 0 ) and (yy < 0)):
            angle = math.atan(xx/yy) + math.pi/2
        if ((xx < 0 ) and (yy >= 0)):
            angle = math.atan(-yy/xx) + math.pi;
        if ((xx >= 0 ) and (yy > 0)):
            angle = math.atan(xx/yy) + 3*math.pi/2;
        
        angle_id = math.floor(angle*NUM_ANGLES/(2*math.pi))
        led_id = math.floor((math.sqrt(xx*xx+yy*yy)+led_dst/2) / led_dst)

        if (led_id >= 0) and (led_id <NUM_LEDS):
            r,g,b = cr.getpixel((x,y))
            cmp[led_id][angle_id].addRGB(r,g,b)
            r,g,b = cr.getpixel((cr.width-x,cr.height-y))
            cmp[led_id+NUM_LEDS][(math.floor(angle_id+NUM_ANGLES/2))%NUM_ANGLES].addRGB(r,g,b) # tohle je stredove soumerne, takze jen ulozim
        #print("angle", angle, "angle_id", angle_id, "led_id", led_id, "x", x, "y", y, "xx", xx, "yy", yy)

# vytvor vysledny obrazek
out = Image.new('RGB' , (NUM_ANGLES, NUM_LEDS*2), 0xffffff)
for x in range(NUM_ANGLES):
    for y in range(NUM_LEDS*2):
        r,g,b = (cmp[y][x]).getComputed()
        #print(r,g,b)
        #print(x, y)
        out.putpixel((x,y), (r,g,b))

out.save(OUT_FILENAME)
print(f'File {OUT_FILENAME} saved.')

# Vygeneruj C++ kod s inicializaci image pole pro Arduino
cpp_filename = "led\\leddisplay_arduino\\image_data.h"
with open(cpp_filename, 'w') as f:
    f.write("#ifndef GENERATED_IMAGE_DATA_H\n")
    f.write("#define GENERATED_IMAGE_DATA_H\n\n")
    f.write("#include <Adafruit_NeoPixel.h>\n\n")
    f.write("#ifndef RGBPIXEL_DEFINED\n")
    f.write("#define RGBPIXEL_DEFINED\n")
    f.write("struct RGBPixel { uint8_t r; uint8_t g; uint8_t b; };\n")
    f.write("#endif\n\n")
    f.write("// Auto-generated image data\n")
    f.write("// Pocet uhlu: {}, pocet LED: {}\n".format(NUM_ANGLES, NUM_LEDS*2))
    f.write("RGBPixel generatedImage[{}][14] = {{\n".format(NUM_ANGLES))

    for angle_id in range(NUM_ANGLES):
        f.write("  { ")
        for led_id in range(NUM_LEDS*2):
            r, g, b = (cmp[led_id][angle_id]).getComputed()
            f.write("{{ {}, {}, {} }}".format(int(r), int(g), int(b)))
            if led_id < NUM_LEDS*2 - 1:
                f.write(", ")
        f.write(" }")
        if angle_id < NUM_ANGLES - 1:
            f.write(",\n")
        else:
            f.write("\n")

    f.write("};\n\n")
    f.write("#endif\n")

print(f'File {cpp_filename} saved.')

# Vygeneruj binarni data pro poslani pres Serial
binary_filename = "led\\leddisplay_arduino\\image.dat"
with open(binary_filename, 'wb') as f:
    for angle_id in range(NUM_ANGLES):
        for led_id in range(NUM_LEDS*2):
            r, g, b = (cmp[led_id][angle_id]).getComputed()
            f.write(bytes([int(r), int(g), int(b)]))

print(f'File {binary_filename} saved.')
print(f'Total data size: {NUM_ANGLES * NUM_LEDS * 2 * 3} bytes')
