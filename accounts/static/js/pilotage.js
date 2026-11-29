/*
 * Interactive charts of the admin analytics page (item 35).
 *
 * - Hover or focus a bar: a tooltip gives its value and its share of the chart's total
 *   (for a month, the split accepted / pending / refused).
 * - Click a bar (or Enter / Space): the other bars fade and a panel under the chart lists
 *   what the bar counts (projects, offers, defenses, or the month's split). Click again,
 *   use the close button or press Escape to go back.
 *
 * The data comes from two json_script blocks rendered by the page (viz-details, viz-mois)
 * and is only ever inserted as text.
 */
(function () {
  'use strict';

  function lire(id) {
    var el = document.getElementById(id);
    return el ? JSON.parse(el.textContent) : null;
  }

  var details = lire('viz-details') || {};
  var mois = {};
  (lire('viz-mois') || []).forEach(function (m) { mois[m.code] = m; });
  var LIMITE = 8;

  function pluriel(n, mot) {
    return n + ' ' + mot + (n > 1 ? 's' : '');
  }

  function element(tag, classe, texte) {
    var el = document.createElement(tag);
    if (classe) el.className = classe;
    if (texte !== undefined) el.textContent = texte;
    return el;
  }

  function cibles(chart) {
    return Array.prototype.slice.call(chart.querySelectorAll('.viz-cible'));
  }

  function total(chart) {
    return cibles(chart).reduce(function (t, b) { return t + Number(b.dataset.valeur); }, 0);
  }

  /* ---------------------------------------------------------------- tooltip */
  var tip = element('div', 'viz-tip');
  tip.setAttribute('role', 'tooltip');
  tip.id = 'viz-tip';
  document.body.appendChild(tip);

  function remplirTip(btn) {
    var chart = btn.closest('.viz-chart');
    var n = Number(btn.dataset.valeur);
    var t = total(chart);
    tip.replaceChildren(
      element('strong', '', btn.dataset.libelle),
      element('div', '', pluriel(n, chart.dataset.vizUnite) + (t ? ' · ' + Math.round(n * 100 / t) + ' % du total' : ''))
    );
    var m = chart.dataset.vizSource === 'mois' ? mois[btn.dataset.code] : null;
    if (m && n) {
      tip.appendChild(element('div', 'viz-tip-meta', m.details.map(function (d) {
        return d.libelle + ' : ' + d.valeur;
      }).join(' · ')));
    }
    tip.appendChild(element('div', 'viz-tip-meta',
      btn.getAttribute('aria-pressed') === 'true' ? 'Cliquez pour fermer le détail' : 'Cliquez pour voir le détail'));
  }

  function placer(x, y) {
    var r = tip.getBoundingClientRect();
    var left = x + 14;
    var top = y + 14;
    if (left + r.width > window.innerWidth - 8) left = x - r.width - 14;
    if (top + r.height > window.innerHeight - 8) top = y - r.height - 14;
    tip.style.left = Math.max(8, left) + 'px';
    tip.style.top = Math.max(8, top) + 'px';
  }

  function montrer(btn, x, y) {
    remplirTip(btn);
    tip.classList.add('is-visible');
    placer(x, y);
  }

  function cacher() {
    tip.classList.remove('is-visible');
  }

  /* ------------------------------------------------------------ detail panel */
  function elements(chart, code) {
    var source = chart.dataset.vizSource;
    if (source === 'mois') {
      return ((mois[code] || {}).details || []).map(function (d) {
        return { titre: d.libelle, valeur: pluriel(d.valeur, 'candidature') };
      });
    }
    var filtre = chart.dataset.vizFiltre;
    return (details[source] || []).filter(function (item) { return (item[filtre] || '') === code; });
  }

  function fermer(chart) {
    chart.classList.remove('has-selection');
    cibles(chart).forEach(function (b) { b.setAttribute('aria-pressed', 'false'); });
    var panneau = chart.querySelector('.viz-detail');
    if (panneau) panneau.hidden = true;
  }

  function afficher(chart, btn, tout) {
    var panneau = chart.querySelector('.viz-detail');
    if (!panneau) return;
    var items = elements(chart, btn.dataset.code);
    var n = Number(btn.dataset.valeur);
    panneau.querySelector('[data-viz-detail-titre]').textContent =
      (chart.dataset.vizTitre ? chart.dataset.vizTitre + ' — ' : '') + btn.dataset.libelle + ' : ' + pluriel(n, chart.dataset.vizUnite);

    var liste = panneau.querySelector('[data-viz-detail-liste]');
    liste.replaceChildren();
    if (!items.length) {
      liste.appendChild(element('li', 'viz-detail-meta', 'Rien à afficher pour cette catégorie.'));
    }
    (tout ? items : items.slice(0, LIMITE)).forEach(function (item) {
      var li = element('li');
      var gauche = element('div', 'text-truncate');
      gauche.appendChild(element('div', 'fw-semibold text-truncate', item.titre));
      if (item.sous_titre) gauche.appendChild(element('div', 'viz-detail-meta text-truncate', item.sous_titre));
      li.appendChild(gauche);
      if (item.valeur) li.appendChild(element('div', 'tabular-nums text-nowrap', item.valeur));
      liste.appendChild(li);
    });

    var reste = items.length - LIMITE;
    var boutonTout = panneau.querySelector('[data-viz-tout]');
    boutonTout.hidden = tout || reste <= 0;
    boutonTout.textContent = 'Afficher ' + (reste > 1 ? 'les ' + reste + ' autres' : "l'autre");
    boutonTout.onclick = function () { afficher(chart, btn, true); };
    panneau.querySelector('[data-viz-fermer]').onclick = function () { fermer(chart); btn.focus(); };
    panneau.hidden = false;
  }

  function basculer(btn) {
    var chart = btn.closest('.viz-chart');
    if (btn.getAttribute('aria-pressed') === 'true') {
      fermer(chart);
    } else {
      cibles(chart).forEach(function (b) { b.setAttribute('aria-pressed', String(b === btn)); });
      chart.classList.add('has-selection');
      afficher(chart, btn, false);
    }
    if (tip.classList.contains('is-visible')) remplirTip(btn);
  }

  /* ----------------------------------------------------------------- wiring */
  document.querySelectorAll('.viz-chart .viz-cible').forEach(function (btn) {
    btn.setAttribute('aria-describedby', 'viz-tip');
    btn.addEventListener('pointermove', function (e) { montrer(btn, e.clientX, e.clientY); });
    btn.addEventListener('pointerleave', cacher);
    btn.addEventListener('focus', function () {
      var r = btn.getBoundingClientRect();
      montrer(btn, r.left + r.width / 2, r.bottom);
    });
    btn.addEventListener('blur', cacher);
    btn.addEventListener('click', function () { basculer(btn); });
  });

  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    cacher();
    document.querySelectorAll('.viz-chart.has-selection').forEach(fermer);
  });
  window.addEventListener('scroll', cacher, { passive: true });
})();
