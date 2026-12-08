# PREFLIGHT — isi semua. Isian path harus ada di disk. Pisahkan banyak path dengan koma.
ENTRI: emmi-bukti-harness
ARENA: Kaggle — Agent Harness on Physical-Engineering's Last Exam
ARENA_URL: https://www.kaggle.com/competitions/physical-engineerings-last-exam
JENIS_LOMBA:      JURI

## GERBANG BUILD — wajib lulus sebelum satu baris kode
ATM_DOSSIER:      ~/workspace/emmi/kaggle/ATM_DOSSIER.md
ATM_SECTION:      Agent Harness — Kaggle
TOP5_DIBEDAH:     Gemini 4 Neon, Claude Opus 5.5, pi-opus, hermes-opus, agy-gemini
HERMES_RISET:     ~/workspace/hermes/research/kaggle-agent-harness.md
ASET_DIPAKAI:     ~/workspace/ASET_GUDANG.md, ~/workspace/emmi/kaggle/repo-bank/INSTALL-LOG.md
ALAT_DIPAKAI:     OpenCode: AKTIF — v2.4.5 di ~/.opencode-v2/bin/opencode + Groq gpt-oss-20b terverifikasi live 6 Des 10:46 WIB (jawab OK, 14 detik, cost $0,0008); Gemini google/gemini-3-flash-preview terhubung (auth OK), kuota habis lagi 8 Des 15:11 WIB (429 saat probe Fase 3, reset besok ~15:00 WIB); provider gemini-openai di ~/.config/opencode/opencode.json sudah ada (terverifikasi agen make.fun); v1 1.19.6 macet di /tmp, jangan dipakai; Gemini CLI: TIDAK_DIPAKAI (ter-install 0.72.0, jalur API-key dicoba 6 Des 10:36 gagal 400 API_KEY_INVALID — butuh OAuth akun Google bersih Mad; dikonfirmasi mati di 3 chat); Perplexity: AKTIF (terverifikasi 6 Des 23:36 WIB di profil default browser — login Nyoba YouTube Free, pertanyaan PLE dijawab + 10 sumber; belum dipakai di entry karena gerbang masih ditahan); Consensus: TIDAK_DIPAKAI (dicek browser 6 Des 10:38, redirect sign-up — butuh akun + API key Mad; dilewati per perintah Mad 18:31 WIB); NotebookLM: TIDAK_DIPAKAI (dicek live 8 Des 01:38 WIB: belum masuk di profil default browser — butuh login Google Mad); Arena.ai: AKTIF (terverifikasi 6 Des 23:36 WIB di profil default — login ahmaddmardadi24@gmail.com, Agent Mode terbuka; belum dipakai di entry karena gerbang masih ditahan); repo gudang: DIPAKAI (ASET_GUDANG.md + repo-bank INSTALL-LOG.md); Hermes: DIPAKAI 6x (attempt 6 BERHASIL 7 Des 15:15 WIB, riset tersimpan di ~/workspace/hermes/research/kaggle-agent-harness.md; attempt 1-5 gagal: 403 sekali, 429 kuota 4x); OpenClaude: TIDAK_DIPAKAI di entry ini (wrapper tersedia, kunci Gemini sama, kuota habis)
HARNESS2:       DIPAKAI: Propose-Probe-Compose k=1 dieksekusi pada task frame 7 Des 2026 (4 run): PROPOSE — kandidat invariant (peringatan wrap-up 80%, WRAP80=1) + kandidat domain (rule pack frame hard-family, RULEPACKS=1) dari bedah Top-5 + riset Harness2; PROBE — reference (RULEPACKS=0, WRAP80=0) skor simulasi 0.1003, domain 0.1075, invariant 0.0385, composed (keduanya) 0.1611; COMPOSE — rule pack DIPERTAHANKAN (perbaiki F07/F20/F28/F29/F03/F06/F02 secara mekanistis; composed skor frame terbaik), WRAP80 TIDAK di-compose ke default (tidak pernah terpicu dalam 2 run, tanpa bukti efek; tetap opt-in via env), guard + resume dipertahankan. Varians antar-run besar (dua referensi: 0.1003 vs 0.0385) — delta skor satu run tidak diklaim sebagai bukti; bukti = perilaku per keluarga. Catatan lengkap: ~/workspace/emmi/kaggle/agent-harness/EXPERIMENTS.md §9.1; file pelajaran: ~/workspace/emmi/kaggle/agent-harness/HARNESS2_LESSON.md
POLA_DITIRU:      Deliverable lengkap yang bisa diparse + jawaban dihitung ulang dari dokumen sumber + skor per tugas/keluarga, dengan jejak bukti yang bisa dicek ulang per klaim.
ARAH_SKOR:        TINGGI
SKOR_PERINGKAT5:  N/A

## GERBANG SUBMIT — wajib lulus sebelum kirim
OPENCLAUDE_LOG:   
OPTUNA_STUDY:     N/A
SKOR_TIRUAN:      
SKOR_FINAL:       
SKOR_ENTRY_LAMA:  6.0
UJI_BUTA:         N/A
RUBRIK_REVIEW:    ~/workspace/emmi/kaggle/agent-brain/rubrik-agent-harness.md
BUKTI_VISUAL:     ~/workspace/emmi/kaggle/agent-harness/writeup/fig1-architecture.svg, ~/workspace/emmi/kaggle/agent-harness/writeup/fig2-score-vs-cost.svg, ~/workspace/emmi/kaggle/agent-harness/writeup/fig3-failure-breakdown.svg

## BLOCKER
(TERSELESAIKAN 7 Des 2026 ~15:20 WIB: blocker Hermes riset kosong SELESAI — attempt 6 berhasil, file ~/workspace/hermes/research/kaggle-agent-harness.md ada di disk, HERMES_RISET terisi; riwayat blocker lama diarsipkan ke BLOCKER-HISTORY.md di folder ini.)

BLOCKER 8 Des 2026 ~21:30 WIB — preflight submit GAGAL, update writeup DITAHAN (jangan kirim ke Kaggle): (1) OPENCLAUDE_LOG kosong — OpenClaude belum login, butuh backend key Mad; (2) SKOR_FINAL kosong + rubrik rata-rata 6,0 < gate 8/10 — draf diperkuat 8 Des malam (Fase 3 + repo baru tusk-creator) tapi review putaran 2 + uji buta belum jalan; butuh kuota Gemini (429 pada 8 Des) dan Fase 3 selesai (retest fire dijadwalkan 9 Des 15:15 WIB, cron kaggle-fase3-lanjutan-2); (3) UJI_BUTA N/A — file uji buta lawan teks lama belum ada (Force_Last wajib). Yang selesai malam ini: repo baru tusk-creator/emmi-bukti-harness live + terverifikasi, WRITEUP-FINAL.md diperkuat, BUKTI_VISUAL + SKOR_ENTRY_LAMA (6.0) terisi.
