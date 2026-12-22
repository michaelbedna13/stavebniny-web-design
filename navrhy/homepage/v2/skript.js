(function () {
  var d = document, $ = function (s) { return d.querySelector(s); };

  // malé logo v liště, až velké odjede
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function (z) { d.body.classList.toggle('posun', !z[0].isIntersecting); }, { rootMargin: '-60px 0px 0px' }).observe($('.velke'));
  } else d.body.classList.add('posun');

  // řez mezi stavem před a po
  var r = $('.rezak'), vstup = r.querySelector('input');
  vstup.addEventListener('input', function () {
    r.style.setProperty('--v', vstup.value);
    vstup.setAttribute('aria-valuetext', 'Nový stav odkrytý z ' + (100 - vstup.value) + ' %');
  });

  // mobilní menu se po výběru nebo klávesou Esc zavře
  var menu = $('.menu');
  menu.addEventListener('click', function (e) { if (e.target.closest('a')) menu.open = false; });
  menu.addEventListener('keydown', function (e) { if (e.key === 'Escape') { menu.open = false; menu.querySelector('summary').focus(); } });

  // zvýraznění vět, které musí potvrdit firma
  $('#poznamky').addEventListener('click', function (e) {
    e.target.textContent = d.body.classList.toggle('ukaz') ? 'Skrýt věty k potvrzení' : 'Ukázat věty k potvrzení';
  });

  // odkaz u služby předvybere typ práce
  d.querySelectorAll('[data-typ]').forEach(function (a) {
    a.addEventListener('click', function () { $('input[name=typ][value="' + a.dataset.typ + '"]').checked = true; });
  });

  // spodní lišta na mobilu zmizí, když je vidět formulář
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function (z) { d.body.classList.toggle('u-formulare', z[0].isIntersecting); }, { threshold: .08 }).observe($('#kontakt'));
  }

  // formulář: kontrola polí, zatím nic neodesílá
  var f = $('form'), stav = f.querySelector('.stav');
  function zkontroluj(i) {
    var t = i.value.trim(), ok = i.type === 'tel' ? t.replace(/\D/g, '').length >= 9 : t.length > 1, p = i.parentNode.querySelector('.chyba');
    if (ok) { i.removeAttribute('aria-invalid'); i.removeAttribute('aria-describedby'); if (p) p.remove(); return true; }
    if (!p) { p = d.createElement('p'); p.className = 'chyba'; p.id = i.id + '-ch'; i.after(p); }
    p.textContent = i.type === 'tel' && t ? 'Číslo má mít aspoň devět číslic.' : i.dataset.chyba;
    i.setAttribute('aria-invalid', 'true'); i.setAttribute('aria-describedby', p.id);
    return false;
  }
  // hláška zmizí už při psaní; při opuštění pole by poskočilo tlačítko a klik by minul
  f.addEventListener('input', function (e) { if (e.target.hasAttribute('aria-invalid')) zkontroluj(e.target); });
  f.addEventListener('submit', function (e) {
    e.preventDefault();
    var spatne = [].filter.call(f.querySelectorAll('[required]'), function (i) { return !zkontroluj(i); });
    if (spatne.length) { stav.textContent = ''; spatne[0].focus(); return; }
    stav.textContent = 'Formulář je vyplněný správně. V návrhu se ale nic neodesílá.';
  });
  $('#f-foto').addEventListener('change', function (e) {
    var k = e.target.files.length;
    $('#f-seznam').textContent = !k ? 'Nepovinné' : k === 1 ? 'Vybraná 1 fotka' : k < 5 ? 'Vybrané ' + k + ' fotky' : 'Vybraných ' + k + ' fotek';
  });
})();
