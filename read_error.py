import requests, numpy as np
from PIL import Image
import re, sys, io

url = "https://lobechat-cloud.d35842305b91be4b48e06ff9a9ad83f5.r2.cloudflarestorage.com/files/495188/4106e371-ff43-4517-89c9-6e414ee2d556.png?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Content-Sha256=UNSIGNED-PAYLOAD&X-Amz-Credential=f6ccfc7b3525564c0e473abfda403fe7%2F20260628%2Fus-east-1%2Fs3%2Faws4_request&X-Amz-Date=20260628T195233Z&X-Amz-Expires=7200&X-Amz-Signature=80604e3435f85232711120c83115b4dc853dcadb86d9f9c2d94b4367f35b7118&X-Amz-SignedHeaders=host&x-id=GetObject"

r = requests.get(url, timeout=15)
img = Image.open(io.BytesIO(r.content))
arr = np.array(img.convert("RGB"))
h, w, _ = arr.shape

print(f"Bild: {w}x{h}")

# Prüfe auf rote/gelbe/grüne Fehlerfarben
red = ((arr[:,:,0] > 180) & (arr[:,:,1] < 80) & (arr[:,:,2] < 80)).sum()
yellow = ((arr[:,:,0] > 200) & (arr[:,:,1] > 180) & (arr[:,:,2] < 80)).sum()
green = ((arr[:,:,0] < 80) & (arr[:,:,1] > 180) & (arr[:,:,2] < 80)).sum()
blue = ((arr[:,:,0] < 80) & (arr[:,:,1] < 80) & (arr[:,:,2] > 180)).sum()
print(f"Rot (Fehler): {red}px")
print(f"Gelb (Warnung): {yellow}px")
print(f"Grün (Erfolg): {green}px")
print(f"Blau (Links): {blue}px")

# Heller Hintergrund?
bright = (arr.mean(axis=2) > 200).sum()
dark = (arr.mean(axis=2) < 50).sum()
print(f"Helle Pixel: {100*bright/arr.size*3:.0f}%")
print(f"Dunkle Pixel: {100*dark/arr.size*3:.0f}%")
