(() => {
  const diam = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const $ = s => document.querySelector(s), $$ = s => document.querySelectorAll(s);
  const gulir = () => $('header')?.classList.toggle('turun', scrollY > 30);
  addEventListener('scroll', gulir, { passive: true }); gulir();

  let lenis = null;
  if (window.gsap) gsap.registerPlugin(ScrollTrigger);
  if (!diam && window.Lenis) {
    lenis = new Lenis({ lerp: 0.11, anchors: { offset: -100 } });
    if (window.gsap) { lenis.on('scroll', ScrollTrigger.update); gsap.ticker.add(t => lenis.raf(t * 1000)); gsap.ticker.lagSmoothing(0); }
  }
  const keGulir = y => lenis ? lenis.scrollTo(y, { immediate: true, force: true }) : scrollTo(0, y);
  let kategori = '', kataCari = '';          // saringan menu bertahan setelah halaman diperbarui
  // pop-up konfirmasi bergaya papan kapur (pengganti confirm() bawaan browser)
  const dialog = document.body.appendChild(document.createElement('dialog'));
  dialog.className = 'tanya';
  dialog.setAttribute('aria-labelledby', 'isi-tanya');
  dialog.setAttribute('data-lenis-prevent', '');
  dialog.innerHTML = `
    <svg viewBox="0 0 100 100" fill="none" stroke="#f4efe0" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <path d="M22 42h48l-5 38q-19 9-38 0z" fill="#c8854b"/><path d="M70 50q18-3 14 11t-19 13"/><path d="M34 31q-7-8 0-17M48 31q-7-8 0-17M61 31q-7-8 0-17"/></svg>
    <p id="isi-tanya"></p>
    <div><button type="button" class="garis" data-tidak>Batal</button><button type="button" data-ya>Ya, lanjut</button></div>`;
  let menunggu = null;
  function konfirmasi(form, tombol) {
    menunggu = { form, tombol };
    dialog.querySelector('p').textContent = form.dataset.tanya;
    dialog.showModal();
    dialog.querySelector('[data-tidak]').focus();
    lenis?.stop();
    if (!diam && window.Motion) Motion.animate(dialog, { opacity: [0, 1], scale: [.7, 1], rotate: [-5, 0] }, { type: 'spring', stiffness: 320, damping: 20 });
  }
  dialog.querySelector('[data-tidak]').onclick = () => dialog.close();
  dialog.querySelector('[data-ya]').onclick = () => {
    const { form, tombol } = menunggu;
    dialog.close();
    form.dataset.setuju = '1';
    form.requestSubmit(tombol);
  };
  dialog.addEventListener('click', e => { if (e.target === dialog) dialog.close(); });   // klik di luar kotak
  dialog.addEventListener('close', () => lenis?.start());

  // peringatan isian form (pengganti gelembung bawaan browser)
  const hapusPeringatan = () => document.querySelectorAll('.ingat').forEach(x => { x.kolom?.removeAttribute('aria-invalid'); x.remove(); });
  let sudahAda = false;
  document.addEventListener('invalid', e => {
    e.preventDefault();
    if (sudahAda) return;                                   // cukup kolom pertama
    sudahAda = true; setTimeout(() => (sudahAda = false));
    hapusPeringatan();
    const k = e.target, v = k.validity;
    k.focus({ preventScroll: true });
    k.scrollIntoView({ block: 'center' });
    const teks = v.valueMissing ? 'Kolom ini wajib diisi.' : v.rangeUnderflow ? `Nilai paling kecil ${k.min}.` :
      v.badInput ? 'Isi dengan angka.' : v.stepMismatch ? 'Angka ini tidak sesuai.' : 'Isian belum sesuai.';
    const p = Object.assign(document.createElement('p'), { className: 'ingat', textContent: teks, kolom: k, id: 'ingat' });
    p.setAttribute('role', 'alert');
    document.body.appendChild(p);
    k.setAttribute('aria-invalid', 'true');
    const r = k.getBoundingClientRect();
    p.style.left = Math.max(8, Math.min(r.left + scrollX, scrollX + document.documentElement.clientWidth - p.offsetWidth - 8)) + 'px';
    p.style.top = r.bottom + scrollY + 10 + 'px';
  }, true);
  document.addEventListener('input', hapusPeringatan);
  document.addEventListener('focusout', hapusPeringatan);

  // kirim form & pindah halaman tanpa memuat ulang browser
  let sibuk = false;
  async function muat(url, opsi = {}, cara = 'push') {
    if (sibuk) return;
    sibuk = true;
    document.body.classList.add('memuat');
    try {
      const res = await fetch(url, opsi);
      if (!res.ok) throw new Error(res.status);
      const doc = new DOMParser().parseFromString(await res.text(), 'text/html');
      const tujuan = new URL(res.url), hash = new URL(url, location.href).hash;
      // halaman login (sesi habis) punya susunan lain: buka secara biasa
      if (!doc.querySelector('header')) return location.assign(res.url);

      const samaHalaman = tujuan.pathname === location.pathname, y = scrollY;
      const totalLama = $('aside .total')?.textContent;
      window.ScrollTrigger?.getAll().forEach(t => t.kill());
      $('header').innerHTML = doc.querySelector('header').innerHTML;
      $('main').innerHTML = doc.querySelector('main').innerHTML;
      $('.pesan').innerHTML = doc.querySelector('.pesan').innerHTML;
      document.title = doc.title;
      if (cara === 'push') history[samaHalaman ? 'replaceState' : 'pushState'](null, '', tujuan.pathname + tujuan.search + hash);
      if (!samaHalaman) { kategori = ''; kataCari = ''; }
      lenis?.resize();
      keGulir(samaHalaman ? y : 0);
      siapkan(!samaHalaman);
      gulir();
      const sasaran = hash && document.getElementById(hash.slice(1));
      if (sasaran) lenis ? lenis.scrollTo(sasaran, { offset: -100 }) : sasaran.scrollIntoView();
      const total = $('aside .total');
      if (!diam && window.Motion && total && total.textContent !== totalLama) Motion.animate(total, { scale: [1.18, 1] }, { type: 'spring', stiffness: 300, damping: 12 });
    } catch (err) {
      $('.pesan').innerHTML = '<p class="error">Gagal memproses. Periksa server, lalu muat ulang halaman.</p>';
      $$('form button').forEach(b => { if (b.dataset.tunggu) { b.disabled = false; delete b.dataset.tunggu; } });
    } finally {
      sibuk = false;
      document.body.classList.remove('memuat');
    }
  }

  document.addEventListener('submit', e => {
    const form = e.target;
    if (form.dataset.tanya && !form.dataset.setuju) {      // tanya dulu lewat pop-up sendiri
      e.preventDefault();
      return konfirmasi(form, e.submitter);
    }
    delete form.dataset.setuju;
    if (!$('header') || form.closest('header')) return;    // login dan logout tetap biasa
    e.preventDefault();
    if (sibuk) return;
    const data = new FormData(form), tombol = e.submitter;
    if (tombol) { tombol.disabled = true; tombol.dataset.tunggu = '1'; }
    muat(form.action, { method: 'POST', body: data });
  });

  document.addEventListener('click', e => {
    const a = e.target.closest('a[href]');
    if (!a || !$('header') || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || a.target) return;
    const url = new URL(a.href);
    const hanyaJangkar = a.getAttribute('href').startsWith('#');
    if (url.origin !== location.origin || hanyaJangkar || a.classList.contains('logo')) return;
    e.preventDefault(); e.stopImmediatePropagation();
    muat(a.href);
  }, true);
  addEventListener('popstate', () => muat(location.href, {}, 'pop'));

  // tombol yang cukup dipasang sekali (berlaku juga untuk isi baru)
  document.addEventListener('click', e => {
    const intip = e.target.closest('[data-intip]'), pilih = e.target.closest('[data-pilih]'), isi = e.target.closest('[data-isi]');
    if (intip) {
      const i = intip.previousElementSibling; i.type = i.type === 'password' ? 'text' : 'password';
      intip.textContent = i.type === 'password' ? 'Lihat' : 'Tutup';
    }
    if (pilih) { kategori = pilih.dataset.pilih; saring(); }
    if (isi) { const u = $('[data-uang]'); u.value = isi.dataset.isi; u.dispatchEvent(new Event('input', { bubbles: true })); }
  });
  document.addEventListener('input', e => {
    if (e.target.matches('[data-cari]')) { kataCari = e.target.value; saring(); }
    if (e.target.matches('[data-uang]')) {
      const s = (+e.target.value || 0) - +e.target.dataset.total;
      $('[data-kembali]').textContent = (s < 0 ? 'Kurang Rp ' : 'Kembali Rp ') + Math.abs(Math.round(s)).toLocaleString('id-ID');
    }
  });
  function saring() {
    $$('[data-pilih]').forEach(x => x.classList.toggle('aktif', x.dataset.pilih === kategori));
    $$('[data-nama]').forEach(k => {
      k.style.display = (!kategori || k.dataset.kategori === kategori) && k.dataset.nama.includes(kataCari.toLowerCase()) ? '' : 'none';
    });
    window.ScrollTrigger?.refresh();
  }

  // debu kapur mengikuti kursor
  if (!diam && matchMedia('(pointer: fine)').matches) {
    let akhir = 0;
    addEventListener('pointermove', e => {
      if (e.timeStamp - akhir < 45) return; akhir = e.timeStamp;
      const d = document.body.appendChild(Object.assign(document.createElement('i'), { className: 'debu' }));
      d.style.left = e.clientX + 'px'; d.style.top = e.clientY + 'px';
      d.animate([{ opacity: .7 }, { opacity: 0, transform: `translate(${Math.random() * 16 - 8}px, 22px) scale(.3)` }], 600).onfinish = () => d.remove();
    });
  }

  // dijalankan setiap isi halaman diganti; animasi masuk hanya untuk halaman baru
  function siapkan(baru) {
    const cari = $('[data-cari]');
    if (cari) { cari.value = kataCari; saring(); }
    const pesan = $$('.pesan p');
    setTimeout(() => pesan.forEach(p => p.remove()), 5000);
    if (diam) return;

    if (window.gsap) {
      gsap.from('.pesan p', { x: 120, opacity: 0, duration: .5, ease: 'back.out(1.7)' });
      if (baru) {
        gsap.utils.toArray('.muncul').forEach(el => gsap.from(el, { y: 44, opacity: 0, duration: .7, ease: 'back.out(1.4)', scrollTrigger: { trigger: el, start: 'top 92%', once: true } }));
        if ($('.coret')) gsap.from('.coret path', { strokeDasharray: 320, strokeDashoffset: 320, duration: 1, delay: .2 });
        if ($('.meja')) gsap.from('.meja > a, .meja button', { scale: .4, opacity: 0, stagger: .025, duration: .35, ease: 'back.out(2)', clearProps: 'all' });
        $$('[data-hitung]').forEach(el => {
          const akhirnya = +el.dataset.hitung, o = { n: 0 };
          gsap.to(o, { n: akhirnya, duration: 1.1, ease: 'power2.out', onUpdate: () => (el.textContent = (el.dataset.awalan || '') + Math.round(o.n).toLocaleString('id-ID')) });
        });
        gsap.utils.toArray('.batang').forEach(b => gsap.from(b, { scaleX: 0, duration: .9, scrollTrigger: { trigger: b, start: 'top 95%', once: true } }));
      }
    }

    if (window.Motion) {
      const { animate, inView, hover, press } = Motion;
      $$('.kartu').forEach((k, i) => {
        if (baru) {
          k.style.opacity = 0;
          inView(k, () => { animate(k, { opacity: [0, 1], y: [36, 0], rotate: [i % 2 ? 3 : -3, 0] }, { duration: .5, delay: (i % 4) * .07 }); }, { amount: .15 });
        }
        hover(k, () => { animate(k, { scale: 1.04, rotate: -1.2 }, { type: 'spring', stiffness: 320, damping: 16 }); return () => animate(k, { scale: 1, rotate: 0 }); });
      });
      press('header button, main button', el => { animate(el, { scale: .93 }, { duration: .1 }); return () => animate(el, { scale: 1 }, { type: 'spring', stiffness: 500, damping: 14 }); });
    }
  }
  siapkan(true);
})();
