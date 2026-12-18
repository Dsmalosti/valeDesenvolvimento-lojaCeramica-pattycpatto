/* Painel da Patricia — interações. Sem JavaScript, tudo continua funcionando por formulário e link. */
(() => {
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const calmo = matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* Menu lateral no celular */
  const abre = $('[data-abre-lateral]'), lateral = $('#lateral');
  if (abre && lateral) {
    abre.addEventListener('click', e => { e.stopPropagation(); const a = lateral.classList.toggle('aberta'); abre.setAttribute('aria-expanded', a); });
    document.addEventListener('click', e => { if (!lateral.contains(e.target)) { lateral.classList.remove('aberta'); abre.setAttribute('aria-expanded', 'false'); } });
  }

  /* Linha de tabela clicável */
  $$('tr[data-href]').forEach(tr => tr.addEventListener('click', e => {
    if (e.target.closest('a, button, form, input')) return;
    location.href = tr.dataset.href;
  }));

  /* Filtro de pedidos */
  $$('[data-filtro]').forEach(f => $$('button', f).forEach(b => b.addEventListener('click', () => {
    $$('button', f).forEach(x => x.classList.toggle('on', x === b));
    $$('tr[data-status]').forEach(tr => { tr.hidden = !!b.dataset.f && tr.dataset.status !== b.dataset.f; });
  })));

  /* Segurar para confirmar (transição 2): só desativa se segurar até encher */
  $$('form[data-segura]').forEach(form => {
    const bt = $('.segura', form), tx = $('span', bt), TEXTO = tx.textContent;
    let pronto = false;
    form.addEventListener('submit', e => { if (!pronto) e.preventDefault(); });
    if (calmo) { form.addEventListener('submit', e => { if (!confirm('Tirar esta peça da loja?')) e.preventDefault(); else pronto = true; }, true); return; }
    const segurar = e => { e.preventDefault(); if (!bt.classList.contains('feito')) { bt.classList.add('segurando'); tx.textContent = 'Continue segurando…'; } };
    const soltar = () => { if (bt.classList.contains('segurando')) { bt.classList.remove('segurando'); tx.textContent = TEXTO; } };
    bt.addEventListener('pointerdown', segurar);
    ['pointerup', 'pointerleave', 'pointercancel'].forEach(ev => bt.addEventListener(ev, soltar));
    bt.addEventListener('keydown', e => { if ((e.key === ' ' || e.key === 'Enter') && !e.repeat) segurar(e); });
    bt.addEventListener('keyup', e => { if (e.key === ' ' || e.key === 'Enter') soltar(); });
    bt.addEventListener('transitionend', e => {
      if (e.pseudoElement === '::before' && bt.classList.contains('segurando')) {
        bt.classList.replace('segurando', 'feito'); tx.textContent = 'Desativada ✓'; pronto = true;
        setTimeout(() => form.submit(), 350);
      }
    });
  });

  /* Botão de ligar que estica (transição 1) */
  $$('.chave input[type=checkbox]').forEach(cb => {
    const k = cb.parentElement.querySelector('.k');
    cb.addEventListener('change', () => {
      if (calmo || !k) return;
      const [de, para] = cb.checked ? [3, 27] : [27, 3], meio = cb.checked ? 3 : 11;
      k.animate([{ left: de + 'px', width: '26px' }, { left: meio + 'px', width: '42px', offset: .45 }, { left: para + 'px', width: '26px' }],
        { duration: 420, easing: 'cubic-bezier(.3,.7,.2,1)' });
    });
  });

  /* Foto: prévia na hora e arrastar e soltar */
  $$('[data-foto]').forEach(caixa => {
    const input = $('input[type=file]', caixa), dica = $('.dica', caixa);
    const mostrar = file => {
      if (!file || !file.type.startsWith('image/')) return;
      let img = $('img', caixa);
      if (!img) { img = document.createElement('img'); img.alt = 'Prévia da nova foto'; caixa.prepend(img); }
      img.src = URL.createObjectURL(file);
      dica.textContent = 'Nova foto: ' + file.name;
      img.animate([{ opacity: 0, transform: 'scale(1.04)' }, { opacity: 1, transform: 'none' }], { duration: calmo ? 1 : 450, easing: 'ease-out' });
    };
    input.addEventListener('change', () => mostrar(input.files[0]));
    ['dragenter', 'dragover'].forEach(ev => caixa.addEventListener(ev, e => { e.preventDefault(); caixa.classList.add('sobre'); }));
    ['dragleave', 'drop'].forEach(ev => caixa.addEventListener(ev, () => caixa.classList.remove('sobre')));
    caixa.addEventListener('drop', e => { e.preventDefault(); if (e.dataTransfer.files.length) { input.files = e.dataTransfer.files; mostrar(input.files[0]); } });
  });

  /* Preço com vírgula: o servidor manda "85.00"; a Patricia vê "85,00".
     Ao enviar, "89,90" volta a ser "89.90" (o formato que o servidor entende). */
  $$('input[name=price]').forEach(campo => {
    // Só em campo de texto: campo de número apagaria o valor com vírgula.
    if (campo.type === 'text' && /^\d+\.\d{1,2}$/.test(campo.value)) campo.value = campo.value.replace('.', ',');
    if (campo.form) campo.form.addEventListener('submit', () => {
      if (campo.value.includes(',')) campo.value = campo.value.replace(/\./g, '').replace(',', '.');
    });
  });
})();
