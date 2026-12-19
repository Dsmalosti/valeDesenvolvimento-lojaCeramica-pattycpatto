/* Patty C Patto — interações do site.
   Tudo aqui é melhoria: sem JavaScript, links e formulários continuam funcionando. */
(() => {
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const calmo = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const esperar = ms => new Promise(r => setTimeout(r, ms));

  /* Entrada das partes de cada seção, uma vez, ao aparecer */
  const io = new IntersectionObserver(entradas => entradas.forEach(e => {
    if (e.isIntersecting) { e.target.classList.add('dentro'); io.unobserve(e.target); }
  }), { rootMargin: '0px 0px -8% 0px' });
  $$('[data-entra]').forEach(el => io.observe(el));

  /* Topo muda de tom ao rolar */
  const topo = $('#topo');
  if (topo) addEventListener('scroll', () => topo.classList.toggle('rolou', scrollY > 12), { passive: true });

  /* Logo e nome: na Home sobem até o topo, sem recarregar; nas outras páginas o link leva para a Home */
  const marca = $('[data-marca]');
  if (marca) marca.addEventListener('click', e => {
    if (location.pathname !== marca.pathname || e.metaKey || e.ctrlKey || e.shiftKey) return;
    e.preventDefault();
    scrollTo({ top: 0, behavior: calmo ? 'auto' : 'smooth' });
  });

  /* Busca que abre suave (transição 8) */
  const busca = $('.busca');
  if (busca) {
    const campo = $('input', busca), lupa = $('button', busca);
    lupa.addEventListener('click', e => {
      e.stopPropagation();
      if (busca.classList.contains('aberta') && campo.value.trim()) return busca.submit();
      busca.classList.add('aberta'); campo.tabIndex = 0;
      setTimeout(() => campo.focus({ preventScroll: true }), 300);
    });
    busca.addEventListener('click', e => e.stopPropagation());
    document.addEventListener('click', () => { if (!campo.value) { busca.classList.remove('aberta'); campo.tabIndex = -1; } });
    campo.addEventListener('keydown', e => { if (e.key === 'Escape') { campo.value = ''; busca.classList.remove('aberta'); lupa.focus(); } });
  }

  /* Menu do celular que nasce do botão (transição 7) */
  const menuBtn = $('.menu-botao'), menu = $('#menu-movel');
  if (menuBtn && menu) {
    const fechar = () => { menu.classList.remove('aberto'); menuBtn.setAttribute('aria-expanded', 'false'); };
    menuBtn.addEventListener('click', e => {
      e.stopPropagation();
      if (menu.classList.contains('aberto')) return fechar();
      const r = menuBtn.getBoundingClientRect(), m = menu.getBoundingClientRect();
      menu.style.transition = 'none';
      menu.style.top = (r.bottom + 8) + 'px';
      menu.style.transformOrigin = `${r.left + r.width / 2 - m.left}px -8px`;
      menu.offsetWidth;
      menu.style.transition = '';
      menu.classList.add('aberto'); menuBtn.setAttribute('aria-expanded', 'true');
    });
    document.addEventListener('click', e => { if (!menu.contains(e.target)) fechar(); });
    document.addEventListener('keydown', e => { if (e.key === 'Escape') fechar(); });
  }

  /* Botão ímã (transição 3) */
  if (!calmo && matchMedia('(hover: hover)').matches) $$('.ima-zona').forEach(zona => {
    const ima = $('.ima', zona), rot = $('span', ima);
    zona.addEventListener('pointermove', e => {
      const r = zona.getBoundingClientRect();
      const dx = e.clientX - (r.left + r.width / 2), dy = e.clientY - (r.top + r.height / 2);
      ima.classList.add('perto');
      ima.style.transform = `translate(${dx * .22}px, ${dy * .22}px)`;
      rot.style.transform = `translate(${dx * .12}px, ${dy * .12}px)`;
    });
    zona.addEventListener('pointerleave', () => { ima.classList.remove('perto'); ima.style.transform = rot.style.transform = ''; });
  });

  /* Foto do palco: troca devagar, como a luz mudando na sala */
  $$('[data-troca]').forEach(palco => {
    const fotos = $$('img', palco);
    if (fotos.length < 2 || calmo) return;
    let i = 0;
    setInterval(() => {
      if (document.hidden) return;
      fotos[i].classList.remove('ativa');
      i = (i + 1) % fotos.length;
      fotos[i].classList.add('ativa');
    }, 6000);
  });

  /* Abas com pílula que escorrega (transição 4) */
  $$('[data-abas]').forEach(abas => {
    const pil = $('.pilula', abas), itens = $$('a, button', abas);
    let atual = Math.max(0, itens.findIndex(x => x.classList.contains('on')));
    const mover = (i, animar) => {
      const b = itens[i];
      if (animar) {
        const rap = '.28s cubic-bezier(.3,.7,.2,1)', atr = '.28s cubic-bezier(.3,.7,.2,1) .09s';
        pil.style.transition = i > atual ? `right ${rap}, left ${atr}` : `left ${rap}, right ${atr}`;
      } else pil.style.transition = 'none';
      pil.style.left = b.offsetLeft + 'px';
      pil.style.right = (abas.clientWidth - b.offsetLeft - b.offsetWidth) + 'px';
      itens.forEach((x, j) => { x.classList.toggle('on', j === i); if (x.getAttribute('role') === 'tab') x.setAttribute('aria-selected', j === i); });
      atual = i;
    };
    itens.forEach((b, i) => b.addEventListener('click', e => {
      if (abas.hasAttribute('data-navega')) {           // na Loja: anima e depois navega
        if (i === atual || e.metaKey || e.ctrlKey) return;
        e.preventDefault(); mover(i, true);
        setTimeout(() => { location.href = b.href; }, calmo ? 0 : 320);
        return;
      }
      if (i === atual) return;
      mover(i, true);
      trocarVitrine(b.dataset.alvo);
    }));
    /* A aba ativa pode estar fora da vista quando há muitas categorias: rola a barra até ela. */
    requestAnimationFrame(() => { mover(atual, false); const b = itens[atual]; abas.scrollLeft = b.offsetLeft - (abas.clientWidth - b.offsetWidth) / 2; });
    addEventListener('resize', () => mover(atual, false));
  });

  function trocarVitrine(id) {
    const alvo = document.getElementById(id); if (!alvo) return;
    const foto = $('#vitrine-foto');
    $$('.prato__info').forEach(x => { x.hidden = x !== alvo; });
    if (foto) {
      foto.classList.add('saindo');
      setTimeout(() => { foto.src = alvo.dataset.foto; foto.alt = alvo.dataset.nome; foto.classList.toggle('foto-estudio', alvo.dataset.estudio === '1'); foto.onload = () => foto.classList.remove('saindo'); }, 200);
    }
    $$('[data-entra]', alvo).forEach(x => x.classList.add('dentro'));
  }

  /* Lista "Saindo do forno": a linha ativa troca a foto fixa */
  $$('[data-lista]').forEach(bloco => {
    const fotos = $$('.lista-foto__foto img', bloco), linhas = $$('.linha-peca', bloco);
    const ativar = i => {
      linhas.forEach((l, j) => l.classList.toggle('ativa', j === i));
      fotos.forEach((f, j) => f.classList.toggle('ativa', j === i));
    };
    linhas.forEach((l, i) => { l.addEventListener('pointerenter', () => ativar(i)); l.addEventListener('focus', () => ativar(i)); });
    if (matchMedia('(hover: none)').matches) {
      const obs = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) ativar(+e.target.dataset.i); }),
        { rootMargin: '-55% 0px -40% 0px' });
      linhas.forEach(l => obs.observe(l));
    }
  });

  /* O tempo de uma peça: controle com balão que balança (transição 9) */
  const ETAPAS = [
    ['Dia 1', 'Modelagem', 'A argila é modelada à mão ou no torno. Brincos e pingentes são cortados e moldados um a um.'],
    ['Dias 2 a 10', 'Secagem lenta', 'A peça seca à sombra, devagar, para não trincar. Aqui, a pressa quebra a peça.'],
    ['Dia 11', 'Primeira queima', 'No forno, a cerca de 900 °C, a argila vira cerâmica. É o que os ceramistas chamam de biscoito.'],
    ['Dia 12', 'Esmaltação', 'Entram os testes, os esmaltes e a mão da Patricia: cada cor é aplicada peça por peça.'],
    ['Dia 13', 'Segunda queima', 'A cerca de 1.200 °C, o esmalte derrete e vira vidro. Nenhuma peça sai igual à outra.'],
    ['Dia 15', 'Pronta para você', 'Depois de esfriar dentro do forno, a peça é conferida, embalada e segue para a sua casa.'],
  ];
  $$('[data-tempo]').forEach(caixa => {
    const trilho = $('.trilho', caixa), bol = $('.bol', caixa), cheio = $('.cheio', caixa), balao = $('.balao', caixa);
    const etapa = $('.tempo__etapa', caixa), [dia, nome, texto] = $$('p', etapa);
    let arrastando = false, ultX = 0, ultT = 0, vel = 0, ang = 0, angVel = 0, idx = 0, p = 0;
    const mostrar = (np, forcar) => {
      p = Math.min(1, Math.max(0, np));
      bol.style.left = cheio.style.width = p * 100 + '%';
      if (calmo) requestAnimationFrame(posicionar);   // sem animação, a mola não roda: posiciona aqui
      const i = Math.round(p * (ETAPAS.length - 1));
      if (i === idx && !forcar) return;
      idx = i;
      const [d, n, t] = ETAPAS[i];
      balao.textContent = n;
      bol.setAttribute('aria-valuenow', i + 1); bol.setAttribute('aria-valuetext', `${d}, ${n}`);
      etapa.classList.add('trocando');
      setTimeout(() => { dia.textContent = d; nome.textContent = n; texto.textContent = t; etapa.classList.remove('trocando'); }, calmo ? 0 : 180);
    };
    /* Segura o balão dentro do trilho (nas pontas ele sairia da tela). Roda com e sem animação. */
    const posicionar = () => {
      const w = balao.offsetWidth, tw = trilho.clientWidth, x = p * tw;
      const desloca = Math.max(0, w / 2 - x - 8) - Math.max(0, x + w / 2 - tw - 8);
      balao.style.transform = `translateX(calc(-50% + ${desloca}px)) rotate(${ang}deg)`;
    };
    const arrastar = e => {
      const r = trilho.getBoundingClientRect(), agora = performance.now();
      vel = (e.clientX - ultX) / Math.max(1, agora - ultT); ultX = e.clientX; ultT = agora;
      mostrar((e.clientX - r.left) / r.width);
    };
    trilho.addEventListener('pointerdown', e => { arrastando = true; trilho.setPointerCapture(e.pointerId); ultX = e.clientX; ultT = performance.now(); arrastar(e); });
    trilho.addEventListener('pointermove', e => { if (arrastando) arrastar(e); });
    const soltar = () => { if (!arrastando) return; arrastando = false; mostrar(idx / (ETAPAS.length - 1)); };
    trilho.addEventListener('pointerup', soltar); trilho.addEventListener('pointercancel', soltar);
    bol.addEventListener('keydown', e => {
      const passo = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[e.key];
      if (e.key === 'Home') mostrar(0); else if (e.key === 'End') mostrar(1);
      else if (passo) mostrar((idx + passo) / (ETAPAS.length - 1)); else return;
      e.preventDefault();
    });
    $$('[data-ir]', caixa).forEach(b => b.addEventListener('click', () => mostrar(+b.dataset.ir / (ETAPAS.length - 1))));
    if (calmo) addEventListener('resize', posicionar);
    if (!calmo) (function mola() {
      const alvo = Math.max(-26, Math.min(26, -vel * 18));
      vel *= .85; angVel += (alvo - ang) * .18; angVel *= .72; ang += angVel;
      posicionar();
      requestAnimationFrame(mola);
    })();
    mostrar(0, true);
  });

  /* Galeria: arrastar com o mouse */
  $$('[data-arrasta]').forEach(fila => {
    let x0 = 0, s0 = 0, ativo = false;
    fila.addEventListener('pointerdown', e => { if (e.pointerType !== 'mouse') return; ativo = true; x0 = e.clientX; s0 = fila.scrollLeft; fila.classList.add('arrastando'); });
    addEventListener('pointermove', e => { if (ativo) fila.scrollLeft = s0 - (e.clientX - x0); });
    addEventListener('pointerup', () => { ativo = false; fila.classList.remove('arrastando'); });
  });

  /* Carregamento que vira conteúdo (transição 5) */
  $$('img[data-revela]').forEach(img => {
    const caixa = img.parentElement;
    const pronto = () => setTimeout(() => caixa.classList.add('carregou'), calmo ? 0 : 250);
    if (img.complete && img.naturalWidth) pronto(); else { img.addEventListener('load', pronto); img.addEventListener('error', pronto); }
  });

  /* Quantidade − e + */
  $$('.qtd').forEach(q => {
    const campo = $('input[type=number]', q);
    $$('[data-qtd]', q).forEach(b => b.addEventListener('click', () => {
      const min = +campo.min || 0, max = +campo.max || 99;
      campo.value = Math.min(max, Math.max(min, (+campo.value || 0) + +b.dataset.qtd));
      if (q.hasAttribute('data-auto')) q.submit();
    }));
    if (q.hasAttribute('data-auto')) campo.addEventListener('change', () => q.submit());
  });

  /* Botão que vira barra de progresso (transição 6): anima e depois envia o formulário */
  $$('form[data-compra]').forEach(form => {
    const bp = $('.bp', form), enche = $('.enche', bp), tx = $('.tx', bp);
    let enviado = false;
    form.addEventListener('submit', async e => {
      if (enviado || calmo) return;
      e.preventDefault(); enviado = true;
      bp.classList.add('barra');
      await esperar(420);
      await enche.animate([{ width: '0%' }, { width: '70%', offset: .6 }, { width: '100%' }], { duration: 900, easing: 'ease-in-out', fill: 'forwards' }).finished;
      bp.classList.replace('barra', 'ok'); tx.textContent = 'Na sacola ✓';
      enche.getAnimations().forEach(a => a.cancel());
      await esperar(450);
      form.submit();
    });
  });

  /* [back-16] Endereço no checkout: o CEP preenche rua, bairro, cidade e estado.
     Usa o ViaCEP (gratuito, sem cadastro); só o CEP sai do site. Se ele falhar, a pessoa digita normalmente. */
  $$('form[data-endereco]').forEach(form => {
    const campo = n => form.elements[n], cep = campo('cep'), aviso = $('[data-aviso]', form);
    const dizer = (texto, ruim) => { aviso.textContent = texto; aviso.classList.toggle('ruim', !!ruim); };
    let ultimo = '';
    const buscar = async () => {
      const d = cep.value.replace(/\D/g, '').slice(0, 8);
      cep.value = d.length > 5 ? d.slice(0, 5) + '-' + d.slice(5) : d;
      if (d.length < 8) { ultimo = ''; return; }
      if (d === ultimo) return;
      ultimo = d;
      try { sessionStorage.setItem('cep', cep.value); } catch (e) { /* navegação privada */ }
      dizer('Procurando o endereço…');
      const corta = new AbortController(), tempo = setTimeout(() => corta.abort(), 6000);
      try {
        const r = await fetch(`https://viacep.com.br/ws/${d}/json/`, { signal: corta.signal });
        if (!r.ok) throw new Error(r.status);
        const e = await r.json();
        if (d !== ultimo) return;                       // a pessoa já digitou outro CEP
        if (e.erro) { dizer('Não achamos esse CEP. Confira os números ou preencha abaixo.', true); return; }
        campo('street').value = e.logradouro || '';     // cidade pequena pode ter um CEP só, sem rua
        campo('district').value = e.bairro || '';
        campo('city').value = e.localidade || '';
        campo('state').value = e.uf || '';
        dizer(e.logradouro ? 'Endereço encontrado. Falta o número.' : 'Cidade encontrada. Complete a rua e o bairro.');
        if (form.contains(document.activeElement)) (e.logradouro ? campo('number') : campo('street')).focus();
      } catch (erro) {
        if (d === ultimo) dizer('Não deu para buscar agora. Preencha o endereço abaixo.', true);
      } finally { clearTimeout(tempo); }
    };
    cep.addEventListener('input', buscar);
    // Já calculou o frete na sacola? O CEP vem de lá. Espera a página abrir: ao voltar de uma peça,
    // o navegador devolve o que a pessoa tinha digitado, e isso não pode ser trocado.
    window.addEventListener('pageshow', () => setTimeout(() => {
      if (cep.value || campo('street').value) return;
      try { cep.value = sessionStorage.getItem('cep') || ''; } catch (e) { /* navegação privada */ }
      if (cep.value) buscar();
    }));
  });

  /* [back-17] Entrega (sacola e checkout). Antes os valores eram inventados aqui; agora o servidor calcula
     (POST /checkout/frete) e devolve as opções prontas. Aqui só mostra e soma no total. */
  const brl = c => (c / 100).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
  const guardar = (k, v) => { try { sessionStorage.setItem(k, v); } catch (e) { /* navegação privada */ } };
  const lembrar = k => { try { return sessionStorage.getItem(k) || ''; } catch (e) { return ''; } };
  const somarFrete = caixa => {
    const marcada = $('[data-opcoes] input:checked', caixa), total = $('[data-total]'), linha = $('[data-linha-frete]');
    const naSacola = caixa.hasAttribute('data-frete');
    linha.hidden = naSacola && !marcada;
    linha.lastElementChild.textContent = marcada ? brl(+marcada.dataset.cents) : 'informe o CEP';
    total.textContent = brl(+total.dataset.total + (marcada ? +marcada.dataset.cents : 0));
  };
  const cotar = async (caixa, numeros) => {
    const opcoes = $('[data-opcoes]', caixa), aviso = $('[data-frete-aviso]', caixa);
    caixa.dataset.cep = numeros;
    opcoes.innerHTML = ''; somarFrete(caixa);
    if (numeros.length !== 8) { aviso.textContent = 'As opções aparecem quando você preenche o CEP.'; return; }
    aviso.textContent = 'Calculando a entrega…';
    try {
      const r = await fetch(caixa.dataset.url, { method: 'POST', headers: { 'X-CSRFToken': caixa.dataset.token },
        body: new URLSearchParams({ cep: numeros, escolhida: lembrar('entrega') }) });
      if (!r.ok) throw new Error(r.status);
      const html = await r.text();
      if (caixa.dataset.cep !== numeros) return;        // a pessoa já trocou o CEP
      opcoes.innerHTML = html; aviso.textContent = '';
      somarFrete(caixa);
    } catch (erro) {
      if (caixa.dataset.cep !== numeros) return;
      caixa.dataset.cep = '';                           // deixa tentar o mesmo CEP de novo
      aviso.textContent = 'Não deu para calcular a entrega. Confira a internet e digite o CEP de novo.';
    }
  };
  $$('[data-frete], [data-entrega]').forEach(caixa => caixa.addEventListener('change', e => {
    if (e.target.name === 'shipping') { guardar('entrega', e.target.value); somarFrete(caixa); }
  }));

  // Sacola: calcula no botão (ou no Enter)
  $$('[data-frete]').forEach(caixa => {
    const cep = $('input', caixa), btn = $('button', caixa);
    cep.addEventListener('input', () => { const d = cep.value.replace(/\D/g, '').slice(0, 8); cep.value = d.length > 5 ? d.slice(0, 5) + '-' + d.slice(5) : d; });
    cep.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); btn.click(); } });
    btn.addEventListener('click', async () => {
      const d = cep.value.replace(/\D/g, '');
      if (d.length !== 8) { cep.focus(); cep.setCustomValidity('Digite os 8 números do CEP'); cep.reportValidity(); cep.setCustomValidity(''); return; }
      guardar('cep', cep.value);                        // [back-16] leva o CEP para o checkout
      btn.disabled = true;
      await cotar(caixa, d);
      btn.disabled = false;
    });
  });

  // Checkout: calcula sozinho quando o CEP fica completo, inclusive ao voltar de outra página
  $$('[data-entrega]').forEach(caixa => {
    const cep = caixa.closest('form').elements.cep, numeros = () => cep.value.replace(/\D/g, '').slice(0, 8);
    const conferir = () => { if (numeros() !== caixa.dataset.cep) cotar(caixa, numeros()); };
    if ($('[data-opcoes]', caixa).children.length) { caixa.dataset.cep = numeros(); somarFrete(caixa); }
    cep.addEventListener('input', conferir);
    window.addEventListener('pageshow', () => setTimeout(() => { if (cep.value) conferir(); }, 30));
  });

  /* [back-17] Máscaras de CPF e celular. No banco ficam só os números. */
  const MASCARAS = {
    cpf: d => {
      d = d.slice(0, 11);
      return d.slice(0, 3) + (d.length > 3 ? '.' + d.slice(3, 6) : '') + (d.length > 6 ? '.' + d.slice(6, 9) : '') + (d.length > 9 ? '-' + d.slice(9) : '');
    },
    celular: d => {
      if (d.length > 11 && d.startsWith('55')) d = d.slice(2);   // +55 do preenchimento automático
      d = d.slice(0, 11);
      if (d.length < 3) return d;
      const corte = d.length > 10 ? 7 : 6;
      return `(${d.slice(0, 2)}) ${d.slice(2, corte)}${d.length > corte ? '-' + d.slice(corte) : ''}`;
    },
  };
  $$('[data-mascara]').forEach(campo => {
    const aplicar = () => { campo.value = MASCARAS[campo.dataset.mascara](campo.value.replace(/\D/g, '')); };
    campo.addEventListener('input', e => { if (!/^delete/.test(e.inputType || '')) aplicar(); });
    if (campo.value) aplicar();
  });

  /* [back-18] Pedido aguardando pagamento: pergunta ao site de tempos em tempos (por até 10 minutos) e, quando
     o pagamento é confirmado, recarrega para mostrar a compra aprovada. Confere na hora em que a pessoa volta do banco. */
  if ($('[data-aguarda]')) {
    const inicio = Date.now();
    let relogio;
    const conferir = async () => {
      clearTimeout(relogio);
      if (!document.hidden) {
        try {
          const r = await fetch(location.href, { cache: 'no-store' });
          if (r.ok && !(await r.text()).includes('data-aguarda')) { location.reload(); return; }
        } catch (e) { /* sem internet: tenta de novo na próxima */ }
      }
      if (Date.now() - inicio < 10 * 60 * 1000) relogio = setTimeout(conferir, 4000);
      else $('[data-aguarda-aviso]').textContent = 'Ainda não recebemos a confirmação. Se você já pagou, recarregue a página daqui a pouco ou fale com a Patricia.';
    };
    relogio = setTimeout(conferir, 3000);
    document.addEventListener('visibilitychange', () => { if (!document.hidden) conferir(); });
  }
})();
