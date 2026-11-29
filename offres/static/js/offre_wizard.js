/*
 * Offer wizard (company supervisor).
 *
 * - 5 steps with a clickable stepper; « Suivant » checks the required fields of the step.
 * - Step 1: choose the host company (mine / existing / new), with a company card.
 * - Step 3: skills shown as chips, one-click suggestions for the chosen field.
 * - Step 4: quick durations.
 * - Live preview of the offer card and a quality checklist in the side column.
 * - Step 5: a recap of everything, each block with a « Modifier » link.
 *
 * All user text is inserted with textContent, never as HTML.
 */
(function () {
  'use strict';

  var form = document.getElementById('offre-form');
  if (!form) return;

  function lire(id, defaut) {
    var el = document.getElementById(id);
    return el ? JSON.parse(el.textContent) : defaut;
  }

  var ENTREPRISES = lire('wizard-entreprises', {});
  var SUGGESTIONS = lire('wizard-competences', {});
  var MON_ENTREPRISE = lire('wizard-mon-entreprise', null);

  var steps = Array.prototype.slice.call(form.querySelectorAll('[data-step]'));
  var stepButtons = Array.prototype.slice.call(document.querySelectorAll('[data-goto]'));
  var prev = form.querySelector('[data-prev]');
  var next = form.querySelector('[data-next]');
  var final = form.querySelector('[data-final]');
  var stepLabel = form.querySelector('[data-step-label]');
  var total = steps.length;
  var current = 1;
  var visited = 1;

  function $(name) { return form.querySelector('[name="' + name + '"]'); }
  function val(name) {
    var checked = form.querySelector('[name="' + name + '"]:checked');
    if (checked) return checked.value;
    var el = $(name);
    return el && el.type !== 'radio' ? el.value.trim() : '';
  }
  function texteOption(name) {
    var el = $(name);
    return el && el.selectedOptions && el.value ? el.selectedOptions[0].textContent.trim() : '';
  }
  function libelleRadio(name) {
    var checked = form.querySelector('[name="' + name + '"]:checked');
    if (!checked) return '';
    var label = checked.closest('label');
    var titre = label && label.querySelector('.fw-semibold');
    return titre ? titre.textContent.trim() : checked.value;
  }
  function el(tag, classe, texte) {
    var e = document.createElement(tag);
    if (classe) e.className = classe;
    if (texte !== undefined) e.textContent = texte;
    return e;
  }
  function competences() {
    return val('competences').split(',').map(function (c) { return c.trim(); }).filter(Boolean);
  }
  function missions() {
    return val('missions').split('\n').map(function (m) { return m.replace(/^[\s\-•*]+/, '').trim(); }).filter(Boolean);
  }
  function dateFr(iso) {
    if (!iso) return '';
    var p = iso.split('-');
    return p.length === 3 ? p[2] + '/' + p[1] + '/' + p[0] : iso;
  }

  /* ------------------------------------------------------------ company */
  function entrepriseCourante() {
    var choix = val('choix_entreprise');
    if (choix === 'mienne' && MON_ENTREPRISE !== null) return ENTREPRISES[MON_ENTREPRISE] || null;
    if (choix === 'existante') return ENTREPRISES[val('entreprise_existante')] || null;
    if (choix === 'nouvelle' && val('ent-nom')) {
      var nom = val('ent-nom');
      var mots = nom.replace(/&/g, ' ').split(/\s+/).filter(function (m) { return /^[\wÀ-ſ]/.test(m); });
      return {
        nom: nom, ville: val('ent-ville'), secteur: val('ent-secteur'), taille: texteOption('ent-taille'),
        initiales: mots.slice(0, 2).map(function (m) { return m[0]; }).join('').toUpperCase() || '?'
      };
    }
    return null;
  }

  function majEntreprise() {
    var choix = val('choix_entreprise');
    form.querySelectorAll('[data-show-when]').forEach(function (bloc) {
      bloc.classList.toggle('d-none', bloc.dataset.showWhen !== choix);
    });
    var carte = form.querySelector('[data-company-card]');
    var e = choix === 'existante' ? ENTREPRISES[val('entreprise_existante')] : null;
    if (carte) {
      carte.classList.toggle('d-none', !e);
      if (e) {
        carte.querySelector('[data-company="initiales"]').textContent = e.initiales;
        carte.querySelector('[data-company="nom"]').textContent = e.nom;
        carte.querySelector('[data-company="details"]').textContent =
          [e.secteur, e.ville, e.taille].filter(Boolean).join(' · ') || 'Fiche à compléter';
      }
    }
  }

  /* ------------------------------------------------------------- skills */
  var chipsBox = form.querySelector('[data-chips]');
  var suggestionsBox = form.querySelector('[data-suggestions]');
  var suggestionsWrap = form.querySelector('[data-suggestions-wrap]');

  function ecrireCompetences(liste) {
    $('competences').value = liste.join(', ');
    $('competences').dispatchEvent(new Event('input', { bubbles: true }));
  }

  function majCompetences() {
    var liste = competences();
    chipsBox.replaceChildren();
    liste.forEach(function (c, i) {
      var chip = el('span', 'chip', c);
      var retirer = el('button', 'chip-remove');
      retirer.type = 'button';
      retirer.setAttribute('aria-label', 'Retirer ' + c);
      retirer.textContent = '×';
      retirer.addEventListener('click', function () {
        var l = competences();
        l.splice(i, 1);
        ecrireCompetences(l);
      });
      chip.appendChild(retirer);
      chipsBox.appendChild(chip);
    });

    var deja = liste.map(function (c) { return c.toLowerCase(); });
    var proposees = (SUGGESTIONS[val('domaine')] || []).filter(function (c) { return deja.indexOf(c.toLowerCase()) < 0; });
    suggestionsBox.replaceChildren();
    proposees.forEach(function (c) {
      var b = el('button', 'chip chip-action', '+ ' + c);
      b.type = 'button';
      b.addEventListener('click', function () { ecrireCompetences(competences().concat([c])); });
      suggestionsBox.appendChild(b);
    });
    suggestionsWrap.hidden = proposees.length === 0;
  }

  /* ------------------------------------------------------------ preview */
  function preview(nom) { return document.querySelector('[data-preview="' + nom + '"]'); }

  function badge(texte, classe) { return el('span', 'badge ' + (classe || 'text-bg-light border'), texte); }

  function majApercu() {
    var e = entrepriseCourante();
    preview('initiales').textContent = e ? e.initiales : '?';
    preview('entreprise').textContent = e ? e.nom : "Entreprise d'accueil";
    var lieu = val('lieu') || (e && e.ville) || '';
    preview('lieu').textContent = [lieu, libelleRadio('modalite')].filter(Boolean).join(' · ');
    preview('titre').textContent = val('titre') || "Titre de l'offre";

    var badges = preview('badges');
    badges.replaceChildren();
    if (val('type')) badges.appendChild(badge(libelleRadio('type'), 'text-bg-primary'));
    if (val('domaine')) badges.appendChild(badge(texteOption('domaine')));
    if (val('niveau_requis')) badges.appendChild(badge(texteOption('niveau_requis')));

    var chips = preview('competences');
    chips.replaceChildren();
    competences().slice(0, 6).forEach(function (c) { chips.appendChild(el('span', 'chip chip-sm', c)); });

    var faits = preview('faits');
    faits.replaceChildren();
    function fait(icone, texte) {
      if (!texte) return;
      var s = el('span');
      var i = el('i', 'bi ' + icone + ' me-1');
      s.appendChild(i);
      s.appendChild(document.createTextNode(texte));
      faits.appendChild(s);
    }
    fait('bi-clock', val('duree'));
    fait('bi-cash-coin', val('gratification') ? val('gratification') + ' DT/mois' : '');
    fait('bi-people', Number(val('nombre_postes')) > 1 ? val('nombre_postes') + ' postes' : '');
    fait('bi-calendar-event', val('date_limite') ? 'Jusqu\'au ' + dateFr(val('date_limite')) : '');
  }

  /* ------------------------------------------------------------ quality */
  var CRITERES = [
    { texte: "Entreprise d'accueil choisie", ok: function () { return !!entrepriseCourante(); } },
    { texte: 'Titre précis (10 caractères ou plus)', ok: function () { return val('titre').length >= 10; } },
    { texte: 'Description détaillée (200 caractères ou plus)', ok: function () { return val('description').length >= 200; } },
    { texte: 'Au moins 2 missions', ok: function () { return missions().length >= 2; } },
    { texte: 'Au moins 3 compétences', ok: function () { return competences().length >= 3; } },
    { texte: 'Niveau requis indiqué', ok: function () { return !!val('niveau_requis'); } },
    { texte: 'Date de début indiquée', ok: function () { return !!val('date_debut'); } },
    { texte: 'Date limite de candidature', ok: function () { return !!val('date_limite'); } },
  ];

  function majQualite() {
    var liste = document.querySelector('[data-quality-list]');
    liste.replaceChildren();
    var ok = 0;
    CRITERES.forEach(function (c) {
      var reussi = c.ok();
      if (reussi) ok += 1;
      var li = el('li', reussi ? 'is-done' : '');
      li.appendChild(el('i', 'bi ' + (reussi ? 'bi-check-circle-fill' : 'bi-circle') + ' me-2'));
      li.appendChild(document.createTextNode(c.texte));
      liste.appendChild(li);
    });
    var score = Math.round(ok * 100 / CRITERES.length);
    document.querySelector('[data-quality-score]').textContent = score + ' %';
    var bar = document.querySelector('[data-quality-bar]');
    bar.style.width = score + '%';
    bar.className = 'progress-bar ' + (score >= 75 ? 'bg-success' : score >= 50 ? 'bg-warning' : 'bg-danger');
  }

  /* ------------------------------------------------------------- counters */
  function majCompteurs() {
    form.querySelectorAll('[data-compteur]').forEach(function (c) {
      var champ = document.getElementById(c.dataset.compteur);
      var n = champ ? champ.value.trim().length : 0;
      var min = Number(c.dataset.minimum);
      c.textContent = n + ' caractère' + (n > 1 ? 's' : '') + (n < min ? ' · ' + min + ' conseillés' : ' ✓');
      c.classList.toggle('text-success', n >= min);
    });
  }

  /* -------------------------------------------------------------- recap */
  function majRecap() {
    var recap = form.querySelector('[data-recap]');
    recap.replaceChildren();
    var e = entrepriseCourante();
    var blocs = [
      [1, 'Entreprise', [["Entreprise d'accueil", e ? [e.nom, e.ville].filter(Boolean).join(' — ') : '']]],
      [2, 'Le poste', [['Titre', val('titre')], ['Type', libelleRadio('type')], ['Domaine', texteOption('domaine')],
                       ['Description', val('description')], ['Missions', missions().map(function (m) { return '• ' + m; }).join('\n')]]],
      [3, 'Le profil', [['Compétences', competences().join(', ')], ['Niveau requis', texteOption('niveau_requis')],
                        ['Profil recherché', val('profil_recherche')]]],
      [4, 'Conditions', [['Durée', val('duree')], ['Début', dateFr(val('date_debut'))], ['Modalité', libelleRadio('modalite')],
                         ['Lieu', val('lieu') || (e && e.ville) || ''], ['Stagiaires', val('nombre_postes')],
                         ['Gratification', val('gratification') ? val('gratification') + ' DT / mois' : 'Non rémunéré'],
                         ['Date limite', dateFr(val('date_limite'))]]],
    ];
    blocs.forEach(function (bloc) {
      var carte = el('div', 'recap-block');
      var tete = el('div', 'd-flex justify-content-between align-items-center mb-2');
      tete.appendChild(el('span', 'fw-semibold', bloc[1]));
      var modifier = el('button', 'btn btn-link btn-sm p-0', 'Modifier');
      modifier.type = 'button';
      modifier.addEventListener('click', function () { aller(bloc[0]); });
      tete.appendChild(modifier);
      carte.appendChild(tete);
      var dl = el('dl', 'row mb-0 small');
      bloc[2].forEach(function (ligne) {
        dl.appendChild(el('dt', 'col-sm-4 text-muted fw-normal', ligne[0]));
        var dd = el('dd', 'col-sm-8', ligne[1] || 'Non renseigné');
        if (!ligne[1]) dd.classList.add('text-muted', 'fst-italic');
        dd.style.whiteSpace = 'pre-line';
        dl.appendChild(dd);
      });
      carte.appendChild(dl);
      recap.appendChild(carte);
    });
  }

  /* --------------------------------------------------------- validation */
  function erreur(champ, message) {
    if (!champ) return;
    champ.classList.add('is-invalid');
    var bloc = champ.closest('.mb-3, .col-md-6, .col-12') || champ.parentElement;
    if (!bloc.querySelector('.js-error')) bloc.appendChild(el('div', 'text-danger small js-error', message));
  }

  function nettoyer(section) {
    section.querySelectorAll('.is-invalid').forEach(function (c) { c.classList.remove('is-invalid'); });
    section.querySelectorAll('.js-error').forEach(function (e) { e.remove(); });
  }

  function etapeValide(n) {
    var section = steps[n - 1];
    nettoyer(section);
    var ok = true;
    function exiger(nom, message) {
      if (!val(nom)) { erreur($(nom), message); ok = false; }
    }
    if (n === 1) {
      var choix = val('choix_entreprise');
      if (!choix) {
        section.querySelector('[role="radiogroup"]').after(el('div', 'text-danger small js-error mb-2', "Choisissez l'entreprise d'accueil."));
        ok = false;
      }
      if (choix === 'existante') exiger('entreprise_existante', 'Choisissez une entreprise dans la liste.');
      if (choix === 'nouvelle') exiger('ent-nom', "Indiquez le nom de l'entreprise.");
    }
    if (n === 2) {
      exiger('titre', 'Donnez un titre à votre offre.');
      exiger('domaine', 'Choisissez le domaine : il détermine qui valide votre offre.');
      exiger('description', 'Décrivez le stage en quelques lignes.');
      if (!val('type')) {
        section.querySelector('[aria-label="Type d\'offre"]').after(el('div', 'text-danger small js-error', 'Choisissez le type.'));
        ok = false;
      }
    }
    if (n === 4) {
      if (val('nombre_postes') && Number(val('nombre_postes')) < 1) { erreur($('nombre_postes'), 'Au moins un stagiaire.'); ok = false; }
      if (val('date_debut') && val('date_limite') && val('date_limite') > val('date_debut')) {
        erreur($('date_limite'), 'La date limite doit précéder le début du stage.');
        ok = false;
      }
    }
    if (!ok) {
      var premier = section.querySelector('.is-invalid, .js-error');
      if (premier) premier.scrollIntoView({ block: 'center', behavior: 'smooth' });
    }
    return ok;
  }

  /* --------------------------------------------------------- navigation */
  function aller(n, initial) {
    current = Math.max(1, Math.min(total, n));
    visited = Math.max(visited, current);
    steps.forEach(function (s) { s.classList.toggle('d-none', Number(s.dataset.step) !== current); });
    stepButtons.forEach(function (b) {
      var k = Number(b.dataset.goto);
      b.classList.toggle('is-done', k < current);
      b.classList.toggle('is-active', k === current);
      b.disabled = k > visited;
      if (k === current) b.setAttribute('aria-current', 'step'); else b.removeAttribute('aria-current');
    });
    prev.classList.toggle('d-none', current === 1);
    next.classList.toggle('d-none', current === total);
    final.classList.toggle('d-none', current !== total);
    stepLabel.textContent = 'Étape ' + current + ' sur ' + total;
    if (current === total) majRecap();
    if (initial) return;
    var titre = steps[current - 1].querySelector('h2');
    if (titre) { titre.setAttribute('tabindex', '-1'); titre.focus({ preventScroll: true }); }
    window.scrollTo({ top: form.closest('[data-wizard]').offsetTop - 16, behavior: 'smooth' });
  }

  next.addEventListener('click', function () { if (etapeValide(current)) aller(current + 1); });
  prev.addEventListener('click', function () { aller(current - 1); });
  stepButtons.forEach(function (b) {
    b.addEventListener('click', function () {
      var cible = Number(b.dataset.goto);
      if (cible <= current || etapeValide(current)) aller(cible);
    });
  });

  // Enter in a one-line field goes to the next step instead of submitting a half-filled offer.
  form.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' && e.target.tagName === 'INPUT' && e.target.type !== 'submit' && current < total) {
      e.preventDefault();
      next.click();
    }
  });

  document.querySelectorAll('[data-duree]').forEach(function (b) {
    b.addEventListener('click', function () {
      $('duree').value = b.dataset.duree;
      $('duree').dispatchEvent(new Event('input', { bubbles: true }));
    });
  });

  /* ------------------------------------------------------------- wiring */
  var modifie = false;
  var envoi = false;
  function toutMettreAJour() {
    majEntreprise();
    majCompetences();
    majApercu();
    majQualite();
    majCompteurs();
  }
  form.addEventListener('input', function () { modifie = true; toutMettreAJour(); });
  form.addEventListener('change', function () { modifie = true; toutMettreAJour(); });
  form.addEventListener('submit', function () { envoi = true; });
  window.addEventListener('beforeunload', function (e) {
    if (modifie && !envoi) { e.preventDefault(); e.returnValue = ''; }
  });

  toutMettreAJour();
  // After a server-side error, open the first step that holds one.
  // When editing an offer (or after an error), every step can be opened directly.
  var erreurServeur = form.querySelector('[data-step] .text-danger, [data-step] .alert-danger');
  if (erreurServeur || $('titre').value) visited = total;
  aller(erreurServeur ? Number(erreurServeur.closest('[data-step]').dataset.step) : 1, true);
})();
