(function () {
  var d = document, $ = function (s) { return d.querySelector(s); };

  // řez mezi stavem před a po
  var r = $('.rezak'), vstup = r.querySelector('input'), sahl = false;
  function nastav(v) { r.style.setProperty('--v', v); vstup.value = v; vstup.setAttribute('aria-valuetext', 'Nový stav odkrytý z ' + Math.round(100 - v) + ' %'); }
  vstup.addEventListener('input', function () { sahl = true; nastav(+vstup.value); });
  var klid = innerWidth < 600 ? 45 : 32;
  nastav(klid);
  if (!matchMedia('(prefers-reduced-motion:reduce)').matches) {
    // jednou po načtení se řez přesune, aby bylo vidět, že jde táhnout
    var od = 78, kam = klid, zac = null;
    nastav(od);
    requestAnimationFrame(function krok(t) {
      if (sahl) return;
      zac = zac || t + 350;
      var p = Math.min(1, Math.max(0, (t - zac) / 1300)), e = 1 - Math.pow(1 - p, 4);
      nastav(od + (kam - od) * e);
      if (p < 1) requestAnimationFrame(krok);
    });
  }

  // podtržení nepotvrzených vět
  var pozn = $('#poznamky');
  pozn.addEventListener('click', function () {
    var ano = d.body.classList.toggle('ciste');
    pozn.textContent = ano ? 'Ukázat podtržení' : 'Skrýt podtržení';
  });

  // mobilní menu se po výběru zavře
  var menu = $('.menu');
  menu.addEventListener('click', function (e) { if (e.target.closest('a')) menu.open = false; });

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
    $('#f-seznam').textContent = !k ? 'Zatím žádná fotka' : k === 1 ? 'Vybraná 1 fotka' : k < 5 ? 'Vybrané ' + k + ' fotky' : 'Vybraných ' + k + ' fotek';
  });
})();
