import requests, numpy as np
from PIL import Image
import io

url = "https://lobechat-cloud.d35842305b91be4b48e06ff9a9ad83f5.r2.cloudflarestorage.com/files/495188/4106e371-ff43-4517-89c9-6e414ee2d556.png?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Content-Sha256=UNSIGNED-PAYLOAD&X-Amz-Credential=f6ccfc7b3525564c0e473abfda403fe7%2F20260628%2Fus-east-1%2Fs3%2Faws4_request&X-Amz-Date=20260628T195233Z&X-Amz-Expires=7200&X-Amz-Signature=80604e3435f85232711120c83115b4dc853dcadb86d9f9c2d94b4367f35b7118&X-Amz-SignedHeaders=host&x-id=GetObject"

r = requests.get(url, timeout=15)
img = Image.open(io.BytesIO(r.content))
arr = np.array(img.convert("RGB"))
h, w = arr.shape[:2]

# Finde Zeilen mit roten Pixeln (Traceback)
red_rows = []
for y in range(h):
    red_count = ((arr[y,:,0] > 180) & (arr[y,:,1] < 80) & (arr[y,:,2] < 80)).sum()
    if red_count > 20:
        red_rows.append((y, red_count))

print(f"Zeilen mit roten Pixeln: {len(red_rows)}")
for y, cnt in red_rows[:30]:
    print(f"  Zeile {y}: {cnt} rote Pixel")

# Finde auch weiße Textzeilen (normale Konsolenausgabe)
print("\n=== Zeilen mit weißen/hellem Text ===")
white_rows = []
for y in range(h):
    white = ((arr[y,:,0] > 180) & (arr[y,:,1] > 180) & (arr[y,:,2] > 180)).sum()
    if white > 50:
        white_rows.append((y, white))

for y, cnt in white_rows[:40]:
    # Extrahiere den Text als Durchschnittsfarbe
    row_data = arr[y]
    # Finde Textbereiche (helle Pixel)
    text_mask = row_data.mean(axis=1) > 128
    text_width = text_mask.sum()
    print(f"  Z{y:4d}: {text_width:4d}px Text")

print(f"\nInsgesamt: {len(white_rows)} helle Textzeilen, {len(red_rows)} rote Zeilen")
