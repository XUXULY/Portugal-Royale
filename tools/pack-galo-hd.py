"""Pack Blender direction sheets into runtime WebP atlases, and check each sprite."""
from pathlib import Path
import os, sys
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get("GALO_RENDER_DIR","/tmp/galo-hd"))
DEST=ROOT/"assets/sprites/galo"
W,H=272,288
def process(team):
    name=['azul','vermelho'][team]
    high=Image.new("RGBA",(W*24,H*16))
    small=Image.new("RGBA",(W//2*24,H//2*16))
    boxes=[]
    for d in range(16):
        sheet=Image.open(OUT/f"{team}-{d:02d}.png").convert("RGBA")
        assert sheet.size==(W*6,H*4),sheet.size
        for c in range(24):
            x,y=c%6*W,c//6*H
            tile=sheet.crop((x,y,x+W,y+H))
            a=tile.getchannel("A")
            bbox=a.point(lambda n:255 if n>8 else 0).getbbox()
            assert bbox and bbox[0]>1 and bbox[1]>1 and bbox[2]<W-1 and bbox[3]<H-1,(name,d,c,bbox)
            assert bbox[3]-bbox[1]>45,(name,d,c,bbox)
            high.paste(tile,(c*W,d*H))
            small.paste(tile.resize((W//2,H//2),Image.Resampling.LANCZOS),(c*W//2,d*H//2))
            boxes.append(bbox)
    high.save(DEST/f"{name}-hd.webp",quality=90,method=4,alpha_quality=100)
    small.save(DEST/f"{name}.webp",quality=91,method=4,alpha_quality=100)
    print(name,len(boxes),"transparent non-clipped frames",high.size,small.size,[(f.name,f.stat().st_size) for f in DEST.glob(f'{name}*.webp')],flush=True)
with ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(process,tuple(map(int,sys.argv[1:])) if len(sys.argv)>1 else (0,1)))
