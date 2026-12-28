# Portofolio Radianto Al-Halim

Portofolio desain grafis dengan objek 3D yang dimodelkan dan dianimasikan di Blender, lalu ditampilkan dengan Three.js.

- **Loading:** garis dieline kemasan tergambar sesuai progres unduhan, lalu terlipat menjadi kotak 3D.
- **Scroll:** tiap proyek punya objek 3D sendiri. Buku terbuka, kotak melipat, kalender membalik.
- **Teknologi:** Vite, Three.js, GSAP ScrollTrigger, Lenis, Blender 5.3.

## Menjalankan

```bash
npm install
npm run dev      # server lokal
npm test         # cek gambar, model, dan klip animasi
npm run build    # hasil di dist/
```

## Mengubah isi

- Teks dan daftar proyek: `src/projects.json` dan `index.html`
- Gambar: `public/img/`
- Model 3D: `blender/build.py`, lalu `npm run models` (perlu Blender dan Python + Pillow di PATH). Hasilnya `public/models/objects.glb`; `blender/objects.blend` bisa dibuka langsung.
- CV (tombol CV di header): `cv/cv.html`, lalu `npm run cv`. Hasilnya `public/CV-Radianto-Al-Halim.pdf`. Pop up CV di situs membaca `cv/cv.html` yang sama.
- Suara lipatan kotak: `public/sound/paper.mp3`, rekaman asli "Road map #1" dari Joseph Sardin, [BigSoundBank](https://bigsoundbank.com/road-map-1-s2796.html), lisensi CC0.
