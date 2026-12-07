# HARNESS2_LESSON — Agent Harness (Kaggle) — pelajaran berbasis bukti
Tanggal: 6 Des 2026. File ini pelajaran dari siklus kerja NYATA entry ini,
bukan karangan. Sumber tiap butir dicantumkan. Tidak ada langkah
Propose-Probe-Compose yang dieksekusi pada kode entry — gerbang build masih
GAGAL (HERMES_RISET kosong) dan kode entry dilarang ditulis sebelum lulus.
Yang dicatat di sini adalah siklus PPC tingkat desain/riset + pelajaran dari
dev run yang sudah jalan.

## Siklus Propose–Probe–Compose tingkat desain (6 Des 2026, bedah Top 5)
- PROPOSE (dari 3 README sample kit resmi, paraphrase, bukan salinan):
  hardening produksi — resume sampai 4x saat macet, retry request gagal
  sampai 8x, kompresi konteks, pin versi (lockfile/hash); plus rule pack
  per keluarga keras dan evidence gate (punya kita).
  Sumber: ~/workspace/emmi/kaggle/research-bedah-top5-2026-12-06.md
- PROBE (dibandingkan dengan perilaku TERUKUR entry kita, bukan dugaan):
  frame 0,0381 → 0,1258 (round 2); mv 0,0169 → 0,0055 REGRESI (desain
  generik, keluarga keras H01/H03/H06/H07 hilang, semua soft check S01–S17
  gagal); fire 0,298 (memo E119, 11 klaim VERIFIED); mean simulasi 0,1431 —
  di atas ambang 0,138 tapi rapuh (ditopang fire saja, 2 dari 3 task G=0).
  Biaya kita $0 (free tier) lawan $17,18/tugas pasangan top paper.
  Sumber: agent-harness/EXPERIMENTS.md §7–§8, devrun/runs/.
- COMPOSE (rencana lompatan, tiap butir terikat ke observasi di atas):
  (1) adopsi hardening sample; (2) pertahankan differentiator kita
  (evidence gate + rule pack + taksonomi kegagalan); (3) perbaiki regresi mv
  + tutup 2 celah guard (claims.json malformed diam-diam jadi "no claims";
  run 0-klaim lolos gate); (4) tabel multi-model + biaya di writeup.
  Sumber: research-bedah-top5-2026-12-06.md ("The real leap").

## Pelajaran berbasis bukti dari dev run (disimpan di self-improve/)
- Evidence gate bekerja: memo E119 membuktikan simulasi GAGAL dengan
  11 klaim VERIFIED — kegagalan yang jujur adalah bukti, bukan aib.
  Sumber: self-improve/LEARNINGS.md, agent-brain/rubrik-agent-harness.md.
- Desain generik kalah: mv attempt 2 pakai satu desain generik (cover 36,
  duct 5", spares 0) dan kehilangan keluarga keras — rule pack per keluarga
  keras dibutuhkan, bukan prompt yang lebih panjang.
  Sumber: EXPERIMENTS.md §8, devrun/runs/mv-conveyance-study/.
- Skor simulasi bukan skor resmi: semua angka 0,1431 dkk adalah simulasi
  manual (bukan Harbor); jangan pernah diklaim sebagai skor resmi.
  Sumber: self-improve/ANTI_PATTERN.md, agent-brain/larangan.md.
- Free tier punya batas nyata: Gemini 20 req/hari (reset ~15:00 WIB),
  Groq 8.000 TPM — Hermes gagal 5x karena kuota, bukan karena prompt salah.
  Sumber: PREFLIGHT.md BLOCKER, hermes-run4-fragment.md.
- Harness² dievaluasi, bukan diimpor: pola Propose–Probe–Compose +
  library EXPERIENCE.md ditiru; framework penuh butuh Vertex AI berbayar +
  internet (dilarang sandbox PLE). Demo lokal framework terverifikasi
  6 Des 23:37 WIB (2/2 task, library diwarisi task kedua).
  Sumber: research-harness2-2026-12-06.md, harness2/runs/demo/demo.json.

## Improvement harness (library) saat ini
- self-improve/LEARNINGS.md — 11 pelajaran Kaggle.
- self-improve/REVIEW-CARDS.md — review 5 Des 2026: 9/10 benar,
  kartu 10 dikoreksi (push 123ffcc terverifikasi, repo lalu suspend).
- File ini — format lesson Harness² untuk entry Agent Harness.

## Langkah PPC berikutnya (direncanakan, belum dieksekusi)
PPC-lite k=1 di 1 dev task (frame, baseline 0,1258) setelah gerbang lulus:
1 referensi + 1 kandidat invariant (retry/resume) + 1 kandidat
domain-specific (rule pack keluarga keras frame) + 1 eksekusi hasil compose.
Bandingkan perilaku (klaim terverifikasi, keluarga keras lolos), bukan
cuma skor. Kalau bukti tidak mendukung, harness lama dipertahankan.
