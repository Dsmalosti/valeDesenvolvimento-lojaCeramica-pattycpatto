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

  /* [back-29] Procurar numa tabela, sem mandar nada ao servidor. Ignora acento e maiúscula. */
  const simples = t => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();
  $$('[data-busca]').forEach(campo => {
    const tabela = $(campo.dataset.busca), vazia = $('[data-busca-vazia]');
    if (!tabela) return;
    campo.closest('[data-busca-caixa]').hidden = false;
    const filtrar = () => {
      const q = simples(campo.value);
      let sobrou = 0;
      $$('tbody tr', tabela).forEach(tr => { tr.hidden = !simples(tr.cells[0].textContent).includes(q); sobrou += !tr.hidden; });
      tabela.hidden = !sobrou; vazia.hidden = !!sobrou;
    };
    campo.addEventListener('input', filtrar);
    if (campo.value) filtrar();   // voltou pelo navegador com o campo preenchido
  });

  /* Segurar para confirmar (transição 2): só desativa se segurar até encher */
  /* O botão pode estar fora do formulário (atributo form="id"), como na galeria de fotos.
     data-segura traz a pergunta de quem usa "reduzir movimento"; data-feito, o texto do fim. */
  $$('form[data-segura]').forEach(form => {
    const bt = $('.segura', form) || (form.id && $(`.segura[form="${form.id}"]`));
    if (!bt) return;
    const tx = $('span', bt), TEXTO = tx.textContent;
    let pronto = false;
    form.addEventListener('submit', e => { if (!pronto) e.preventDefault(); });
    if (calmo) { form.addEventListener('submit', e => { if (!confirm(form.dataset.segura || 'Tirar esta peça da loja?')) e.preventDefault(); else pronto = true; }, true); return; }
    /* [back-29] + reportValidity: se falta marcar algo obrigatório, avisa em vez de encher */
    const segurar = e => { e.preventDefault(); if (bt.type === 'submit' && !form.reportValidity()) return; if (!bt.classList.contains('feito')) { bt.classList.add('segurando'); tx.textContent = 'Continue segurando…'; } };
    const soltar = () => { if (bt.classList.contains('segurando')) { bt.classList.remove('segurando'); tx.textContent = TEXTO; } };
    bt.addEventListener('pointerdown', segurar);
    ['pointerup', 'pointerleave', 'pointercancel'].forEach(ev => bt.addEventListener(ev, soltar));
    bt.addEventListener('keydown', e => { if ((e.key === ' ' || e.key === 'Enter') && !e.repeat) segurar(e); });
    bt.addEventListener('keyup', e => { if (e.key === ' ' || e.key === 'Enter') soltar(); });
    bt.addEventListener('transitionend', e => {
      if (e.pseudoElement === '::before' && bt.classList.contains('segurando')) {
        bt.classList.replace('segurando', 'feito'); tx.textContent = form.dataset.feito || 'Desativada ✓'; pronto = true;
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

  /* Fotos: escolher ou arrastar várias, ver a prévia e diminuir antes de enviar.
     A foto do celular (3 a 5 MB) vira WebP de até 1600 px (uns 200 KB): o envio fica rápido
     e cabe no limite do servidor (5 MB por envio). Sem JavaScript, o campo envia como está. */
  const LADO = 1600, LIMITE = 5 * 1024 * 1024;
  const diminuir = async file => {
    if (!file.type.startsWith('image/') || !window.createImageBitmap) return file;
    try {
      const bmp = await createImageBitmap(file);
      const k = Math.min(1, LADO / Math.max(bmp.width, bmp.height));
      const c = document.createElement('canvas');
      c.width = Math.round(bmp.width * k); c.height = Math.round(bmp.height * k);
      c.getContext('2d').drawImage(bmp, 0, 0, c.width, c.height);
      const gerar = tipo => new Promise(ok => c.toBlob(ok, tipo, 0.85));
      let blob = await gerar('image/webp');
      if (!blob || blob.type !== 'image/webp') blob = await gerar('image/jpeg');   // Safari antigo não gera WebP
      if (!blob || blob.size >= file.size) return file;
      const ext = blob.type === 'image/webp' ? 'webp' : 'jpg';
      return new File([blob], file.name.replace(/\.[^.]+$/, '') + '.' + ext, { type: blob.type });
    } catch { return file; }
  };
  $$('[data-foto]').forEach(caixa => {
    const input = $('input[type=file]', caixa), galeria = caixa.closest('[data-fotos]');
    const aviso = $('[data-aviso-fotos]'), dica = $('.dica', caixa), DICA = dica.textContent;
    const avisar = txt => { if (aviso) { aviso.textContent = txt; aviso.hidden = !txt; } };
    const receber = async lista => {
      $$('.galeria-adm__foto--nova', galeria || document).forEach(f => f.remove());
      avisar('');
      let files = [...lista].filter(f => f.type.startsWith('image/'));
      const vagas = galeria ? Number(galeria.dataset.max) - Number(galeria.dataset.tem) : files.length;
      if (files.length > vagas) { avisar(`Cabem mais ${vagas} ${vagas === 1 ? 'foto' : 'fotos'} nesta peça. Fiquei com as primeiras.`); files = files.slice(0, Math.max(0, vagas)); }
      dica.textContent = 'Preparando as fotos…';
      files = await Promise.all(files.map(diminuir));
      const dt = new DataTransfer(); files.forEach(f => dt.items.add(f)); input.files = dt.files;
      const total = files.reduce((s, f) => s + f.size, 0);
      if (total > LIMITE) avisar('Essas fotos juntas passam de 5 MB. Envie em duas vezes: salve com metade e depois mande o resto.');
      dica.textContent = files.length ? `${files.length} ${files.length === 1 ? 'foto nova' : 'fotos novas'}: salve para guardar` : DICA;
      files.forEach(file => {
        const fig = document.createElement('figure'); fig.className = 'galeria-adm__foto galeria-adm__foto--nova';
        const img = document.createElement('img'); img.src = URL.createObjectURL(file); img.alt = 'Prévia da foto nova';
        const leg = document.createElement('figcaption'); leg.innerHTML = '<span class="selo">Nova</span>';
        fig.append(img, leg); caixa.before(fig);
        img.animate([{ opacity: 0, transform: 'scale(1.04)' }, { opacity: 1, transform: 'none' }], { duration: calmo ? 1 : 450, easing: 'ease-out' });
      });
    };
    input.addEventListener('change', () => receber(input.files));   // trocar input.files pelo código não dispara "change"
    ['dragenter', 'dragover'].forEach(ev => caixa.addEventListener(ev, e => { e.preventDefault(); caixa.classList.add('sobre'); }));
    ['dragleave', 'drop'].forEach(ev => caixa.addEventListener(ev, () => caixa.classList.remove('sobre')));
    caixa.addEventListener('drop', e => { e.preventDefault(); if (e.dataTransfer.files.length) receber(e.dataTransfer.files); });
    // Não deixa enviar acima do limite (o servidor recusaria com uma página de erro)
    if (input.form) input.form.addEventListener('submit', e => {
      const total = [...input.files].reduce((s, f) => s + f.size, 0);
      if (total > LIMITE) { e.preventDefault(); avisar('Essas fotos juntas passam de 5 MB. Envie em duas vezes.'); aviso && aviso.scrollIntoView({ block: 'center' }); }
    });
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

  /* [back-12-promocoes] Promoção: atalhos para marcar peças e o preço com desconto na hora.
     A conta é a mesma do servidor (Product.final_cents), que é quem vale. */
  $$('form[data-promo]').forEach(form => {
    const desconto = $('[name=percent]', form), caixas = $$('[name=product_ids]', form), conta = $('[data-conta]', form);
    const inicio = $('[name=starts_on]', form), fim = $('[name=ends_on]', form);
    const brl = c => (c / 100).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
    const atualizar = () => {
      const pct = Number(desconto.value), vale = Number.isInteger(pct) && pct >= 1 && pct <= 90;
      caixas.forEach(cb => {
        const cheio = Number(cb.dataset.preco), valor = $('[data-valor]', cb.closest('label'));
        if (!cb.checked || !vale) { valor.textContent = brl(cheio); return; }
        const s = document.createElement('s'); s.textContent = brl(cheio);
        valor.replaceChildren(s, ' ' + brl(Math.floor((cheio * (100 - pct) + 50) / 100)));
      });
      const n = caixas.filter(cb => cb.checked).length;
      conta.textContent = n ? `(${n} ${n === 1 ? 'marcada' : 'marcadas'})` : '';
      fim.min = inicio.value;
    };
    $('[data-atalhos]', form).hidden = !caixas.length;
    $$('[data-marca]', form).forEach(b => b.addEventListener('click', () => {
      const m = b.dataset.marca;
      caixas.forEach(cb => { if (!m) cb.checked = false; else if (m === 'todas' || cb.dataset.cat === m) cb.checked = true; });
      atualizar();
    }));
    form.addEventListener('input', atualizar);
    atualizar();
  });
})();
