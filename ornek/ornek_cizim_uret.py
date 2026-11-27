"""Deneme çizimi üretir: ornek/ornek_plan.dxf (13 kapı yayı, 3 pencere bloğu, tuzaklar).
Çalıştır:  .venv\\Scripts\\python ornek\\ornek_cizim_uret.py   (ezdxf gerekir: pip install ezdxf)
Beklenen: "kapıları say" -> 13, "PENCERE-90 bloklarını say" -> 2, "DUVAR katmanını say" -> 5."""
from pathlib import Path

import ezdxf

doc = ezdxf.new("R2018")
doc.layers.add("KAPILAR", color=3)
doc.layers.add("DUVAR", color=7)
doc.layers.add("PENCERE", color=4)
msp = doc.modelspace()

for ad in ("PENCERE-90", "PENCERE-120"):
    b = doc.blocks.new(ad)
    b.add_lwpolyline([(0, 0), (0.9 if ad.endswith("90") else 1.2, 0)])

for i in range(13):  # kapı yayları
    x, y = (i % 5) * 4.0, (i // 5) * 4.0
    msp.add_arc((x, y), radius=0.9, start_angle=0, end_angle=90, dxfattribs={"layer": "KAPILAR"})
    msp.add_line((x, y), (x + 0.9, y), dxfattribs={"layer": "KAPILAR"})  # kapı kanadı: yay değil, sayılmamalı

for i in range(4):  # duvar: 4 çizgi + 1 yay (kapı sayısına karışmamalı)
    msp.add_line((-1, i * 4.0), (20, i * 4.0), dxfattribs={"layer": "DUVAR"})
msp.add_arc((25, 0), radius=2, start_angle=0, end_angle=180, dxfattribs={"layer": "DUVAR"})

msp.add_blockref("PENCERE-90", (2, 13), dxfattribs={"layer": "PENCERE"})
msp.add_blockref("PENCERE-90", (6, 13), dxfattribs={"layer": "PENCERE"})
msp.add_blockref("PENCERE-120", (10, 13), dxfattribs={"layer": "PENCERE"})

doc.layout("Layout1").add_arc((5, 5), radius=1, start_angle=0, end_angle=90, dxfattribs={"layer": "KAPILAR"})  # paftada: sayılmamalı

yol = Path(__file__).with_name("ornek_plan.dxf")
doc.saveas(yol)
print(f"Yazıldı: {yol}")
