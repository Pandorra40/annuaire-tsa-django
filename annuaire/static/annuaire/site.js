(function () {
  const html = document.documentElement
  const tailles = ['text-sm', 'text-md', 'text-lg', 'text-xl']
  let idx = 1

  function lire(cle, defaut) {
    try {
      return localStorage.getItem(cle) ?? defaut
    } catch {
      return defaut
    }
  }

  function ecrire(cle, valeur) {
    try {
      localStorage.setItem(cle, valeur)
    } catch {
      // stockage indisponible : le réglage reste appliqué pour cette session
    }
  }

  idx = Number(lire('tailleIdx', '1'))
  if (!Number.isInteger(idx) || idx < 0 || idx > 3) idx = 1
  if (lire('lecture', '0') === '1') html.classList.add('lecture')
  if (lire('contraste', '0') === '1') html.classList.add('contraste')
  if (lire('falc', '0') === '1') html.classList.add('falc')

  function appliquer() {
    tailles.forEach((t) => {
      html.classList.remove(t)
    })
    html.classList.add(tailles[idx] || 'text-md')
    const lecture = html.classList.contains('lecture')
    const contraste = html.classList.contains('contraste')
    document.querySelectorAll('[data-lecture]').forEach((b) => {
      b.setAttribute('aria-pressed', lecture ? 'true' : 'false')
      const mobile = b.classList.contains('border')
      b.classList.toggle('bg-amber-100', lecture)
      b.classList.toggle('text-amber-700', lecture)
      b.classList.toggle('border-amber-300', lecture && mobile)
      b.classList.toggle('text-gray-600', !lecture && !mobile)
      b.classList.toggle('hover:bg-gray-100', !lecture && !mobile)
      b.classList.toggle('border-gray-300', !lecture && mobile)
      b.classList.toggle('text-gray-700', !lecture && mobile)
    })
    document.querySelectorAll('[data-contraste]').forEach((b) => {
      b.setAttribute('aria-pressed', contraste ? 'true' : 'false')
      const mobile = b.classList.contains('border')
      b.classList.toggle('bg-gray-900', contraste)
      b.classList.toggle('text-white', contraste)
      b.classList.toggle('border-gray-900', contraste && mobile)
      b.classList.toggle('text-gray-600', !contraste && !mobile)
      b.classList.toggle('hover:bg-gray-100', !contraste && !mobile)
      b.classList.toggle('border-gray-300', !contraste && mobile)
      b.classList.toggle('text-gray-700', !contraste && mobile)
    })
    document.querySelectorAll('[data-falc]').forEach((b) => {
      b.setAttribute('aria-pressed', html.classList.contains('falc') ? 'true' : 'false')
    })
  }

  appliquer()

  document.querySelectorAll('[data-reduire]').forEach((b) => {
    b.addEventListener('click', () => {
      if (idx > 0) idx -= 1
      ecrire('tailleIdx', String(idx))
      appliquer()
    })
  })

  document.querySelectorAll('[data-agrandir]').forEach((b) => {
    b.addEventListener('click', () => {
      if (idx < tailles.length - 1) idx += 1
      ecrire('tailleIdx', String(idx))
      appliquer()
    })
  })

  function bascule(classe, cle) {
    html.classList.toggle(classe)
    ecrire(cle, html.classList.contains(classe) ? '1' : '0')
    appliquer()
  }

  document.querySelectorAll('[data-lecture]').forEach((b) => {
    b.addEventListener('click', () => {
      bascule('lecture', 'lecture')
    })
  })
  document.querySelectorAll('[data-contraste]').forEach((b) => {
    b.addEventListener('click', () => {
      bascule('contraste', 'contraste')
    })
  })
  document.querySelectorAll('[data-falc]').forEach((b) => {
    b.addEventListener('click', () => {
      bascule('falc', 'falc')
    })
  })

  const bouton = document.querySelector('[data-menu]')
  const menu = document.getElementById('mobile-menu')
  if (bouton && menu) {
    bouton.addEventListener('click', () => {
      menu.classList.toggle('hidden')
      const ouvert = !menu.classList.contains('hidden')
      bouton.setAttribute('aria-expanded', ouvert ? 'true' : 'false')
      bouton.setAttribute('aria-label', ouvert ? 'Fermer le menu' : 'Ouvrir le menu')
    })
  }

  document.querySelectorAll('[data-filtres]').forEach((b) => {
    const cible = document.getElementById(b.getAttribute('aria-controls') || '')
    if (!cible) return
    b.addEventListener('click', () => {
      cible.classList.toggle('hidden')
      const ouvert = !cible.classList.contains('hidden')
      b.setAttribute('aria-expanded', ouvert ? 'true' : 'false')
    })
  })

  const typeChamp = document.getElementById('id_type')
  const labelAdeli = document.querySelector('[data-label-adeli]')
  const aideAdeli = document.querySelector('[data-aide-adeli]')
  function majIdentifiant() {
    if (!typeChamp || !labelAdeli || !aideAdeli) return
    const structure = typeChamp.value === 'Structure'
    labelAdeli.textContent = structure ? 'Numéro SIRET ou FINESS (facultatif)' : 'Numéro RPPS ou ADELI *'
    if (structure) {
      aideAdeli.textContent = 'Facultatif pour une structure. Un SIRET ou un FINESS aide à la vérifier plus vite.'
    } else {
      aideAdeli.innerHTML = '11 chiffres (RPPS) ou 9 chiffres (ADELI). Les deux sont acceptés. Sans ce numéro, la suggestion est refusée. Où le trouver : sur une ordonnance, une feuille de soins, la carte professionnelle, ou sur <a href="https://annuaire.sante.fr/" target="_blank" rel="noopener" class="underline hover:text-gray-700">annuaire.sante.fr</a> (recherche par nom et ville).'
    }
  }
  if (typeChamp) {
    typeChamp.addEventListener('change', majIdentifiant)
    majIdentifiant()
  }

  document.querySelectorAll('[data-video]').forEach((b) => {
    b.addEventListener('click', (ev) => {
      ev.preventDefault()
      const id = b.getAttribute('data-video') || ''
      if (!/^[A-Za-z0-9_-]{6,20}$/.test(id)) return
      const cadre = document.createElement('iframe')
      cadre.src = 'https://www.youtube-nocookie.com/embed/' + id + '?autoplay=1&rel=0'
      cadre.title = b.getAttribute('data-titre') || 'Vidéo'
      cadre.className = 'w-full h-full'
      cadre.allow = 'accelerometer; autoplay; encrypted-media; gyroscope; picture-in-picture'
      cadre.referrerPolicy = 'strict-origin-when-cross-origin'
      cadre.allowFullscreen = true
      b.replaceWith(cadre)
    })
  })

  const ouvrirLieu = document.querySelector('[data-ouvrir-lieu2]')
  const lieu2 = document.querySelector('[data-lieu2]')
  const retirerLieu = document.querySelector('[data-retirer-lieu2]')
  if (ouvrirLieu && lieu2) {
    ouvrirLieu.addEventListener('click', () => {
      lieu2.classList.remove('hidden')
      ouvrirLieu.classList.add('hidden')
    })
  }
  if (retirerLieu && lieu2 && ouvrirLieu) {
    retirerLieu.addEventListener('click', () => {
      lieu2.querySelectorAll('input').forEach((champ) => {
        champ.value = ''
      })
      lieu2.classList.add('hidden')
      ouvrirLieu.classList.remove('hidden')
    })
  }

  document.querySelectorAll('[data-compteur-pour]').forEach((compteur) => {
    const champ = document.getElementById(compteur.getAttribute('data-compteur-pour') || '')
    if (!champ) return
    const max = champ.getAttribute('maxlength') || ''
    const maj = () => {
      compteur.textContent = champ.value.length + ' / ' + max
    }
    champ.addEventListener('input', maj)
    maj()
  })

  const formSignaler = document.querySelector('[data-signaler]')
  if (formSignaler) {
    const motif = formSignaler.querySelector('[name="motif"]')
    const correction = formSignaler.getAttribute('data-motif-correction') || ''
    const retrait = formSignaler.getAttribute('data-motif-retrait') || ''
    function majSignalement() {
      const valeur = motif ? motif.value : ''
      const estCorrection = valeur === correction
      const estRetrait = valeur === retrait
      formSignaler.querySelectorAll('[data-bloc-retrait]').forEach((el) => el.classList.toggle('hidden', !estRetrait))
      formSignaler.querySelectorAll('[data-bloc-correction], [data-bloc-correction-aide]').forEach((el) => el.classList.toggle('hidden', !estCorrection))
      formSignaler.querySelectorAll('[data-bloc-detail]').forEach((el) => el.classList.toggle('hidden', estCorrection))
      formSignaler.querySelectorAll('[data-detail-obligatoire]').forEach((el) => el.classList.toggle('hidden', estRetrait))
      formSignaler.querySelectorAll('[data-detail-optionnel]').forEach((el) => el.classList.toggle('hidden', !estRetrait))
      const titre = formSignaler.querySelector('[data-titre-signalement]')
      if (titre) titre.textContent = estCorrection ? 'Votre demande de correction' : 'Détails du signalement'
    }
    if (motif) motif.addEventListener('change', majSignalement)
    formSignaler.querySelectorAll('input[name="rubrique"]').forEach((boite) => {
      boite.addEventListener('change', () => {
        const panneau = formSignaler.querySelector('[data-panneau="' + boite.value + '"]')
        if (!panneau) return
        panneau.classList.toggle('ouvert', boite.checked)
        if (!boite.checked) {
          panneau.querySelectorAll('textarea, select').forEach((champ) => {
            champ.value = ''
          })
        }
      })
    })
    majSignalement()
  }

  function normaliser(texte) {
    return (texte || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()
  }

  const formCra = document.querySelector('[data-cra]')
  if (formCra) {
    const champQ = formCra.querySelector('[name="q"]')
    const champCat = formCra.querySelector('[name="cat"]')
    const champRegion = formCra.querySelector('[data-cra-region]')
    const actif = 'bg-gray-900 text-white border-gray-900'
    const inactif = 'bg-white text-gray-700 border-gray-200 hover:border-gray-400'
    function filtrerCra() {
      const q = (champQ && champQ.value ? champQ.value : '').trim()
      const cat = champCat ? champCat.value : 'CRA'
      const region = champRegion ? champRegion.value : ''
      const jetons = normaliser(q).split(/\s+/).filter(Boolean)
      let total = 0
      formCra.querySelectorAll('button[data-region]').forEach((bouton) => {
        const cats = (bouton.getAttribute('data-cats') || '').split(/\s+/)
        const visible = cat === 'tous' || cats.indexOf(cat) !== -1
        bouton.classList.toggle('hidden', !visible)
        const choisi = region && bouton.getAttribute('data-region') === region
        bouton.setAttribute('aria-pressed', choisi ? 'true' : 'false')
        bouton.classList.remove('bg-gray-900', 'text-white', 'border-gray-900', 'bg-white', 'text-gray-700', 'border-gray-200', 'hover:border-gray-400')
        bouton.classList.add(...(choisi ? actif : inactif).split(' '))
        if (!visible && choisi && champRegion) champRegion.value = ''
      })
      const regionActive = champRegion ? champRegion.value : ''
      document.querySelectorAll('[data-centre]').forEach((article) => {
        const okCat = cat === 'tous' || article.getAttribute('data-categorie') === cat
        const okRegion = !regionActive || article.getAttribute('data-region') === regionActive
        const blob = article.getAttribute('data-recherche') || ''
        const okQ = jetons.every((j) => blob.indexOf(j) !== -1)
        const visible = okCat && okRegion && okQ
        article.classList.toggle('hidden', !visible)
        if (visible) total += 1
      })
      document.querySelectorAll('[data-cra-groupe]').forEach((groupe) => {
        const reste = groupe.querySelector('[data-centre]:not(.hidden)')
        groupe.classList.toggle('hidden', !reste)
      })
      const pret = Boolean(regionActive || q)
      const invite = document.querySelector('[data-cra-invite]')
      const vide = document.querySelector('[data-cra-vide]')
      const liste = document.querySelector('[data-cra-liste]')
      const compte = document.querySelector('[data-cra-compte]')
      const intim = document.querySelector('[data-intimagir]')
      if (invite) invite.classList.toggle('hidden', pret)
      if (vide) vide.classList.toggle('hidden', !pret || total > 0)
      if (liste) liste.classList.toggle('hidden', !pret || total === 0)
      if (compte) {
        compte.classList.toggle('hidden', !pret)
        compte.textContent = total + (total > 1 ? ' centres trouvés' : ' centre trouvé') + (regionActive ? ' en ' + regionActive : '')
      }
      if (intim) intim.classList.toggle('hidden', cat !== 'IntimAgir')
      const params = new URLSearchParams()
      if (q) params.set('q', q)
      if (cat && cat !== 'CRA') params.set('cat', cat)
      if (regionActive) params.set('region', regionActive)
      const suite = params.toString()
      history.replaceState(null, '', suite ? '/cra?' + suite : '/cra')
    }
    formCra.addEventListener('submit', (ev) => {
      ev.preventDefault()
      filtrerCra()
    })
    if (champQ) champQ.addEventListener('input', filtrerCra)
    if (champCat) champCat.addEventListener('change', filtrerCra)
    formCra.querySelectorAll('button[data-region]').forEach((bouton) => {
      bouton.addEventListener('click', (ev) => {
        ev.preventDefault()
        if (!champRegion) return
        const nom = bouton.getAttribute('data-region') || ''
        champRegion.value = champRegion.value === nom ? '' : nom
        filtrerCra()
      })
    })
  }

  document.querySelectorAll('form[method="get"] input[type="search"]').forEach((champ) => {
    if (champ.closest('[data-cra]')) return
    const form = champ.form
    if (!form) return
    let minuteur = 0
    champ.addEventListener('input', () => {
      window.clearTimeout(minuteur)
      minuteur = window.setTimeout(() => {
        try {
          sessionStorage.setItem('recherche-focus', '1')
        } catch {
          // stockage indisponible : la recherche part quand même
        }
        form.requestSubmit()
      }, 350)
    })
  })
  document.querySelectorAll('[data-contact-fermer]').forEach((b) => {
    b.addEventListener('click', () => {
      const bloc = b.closest('details')
      if (bloc) bloc.open = false
    })
  })

  document.querySelectorAll('[data-copier-lien]').forEach((b) => {
    b.addEventListener('click', async () => {
      const url = window.location.href
      try {
        if (!navigator.clipboard || !navigator.clipboard.writeText) throw new Error('copy')
        await navigator.clipboard.writeText(url)
        b.textContent = 'Lien copié !'
        setTimeout(() => {
          b.textContent = 'Copier le lien'
        }, 2000)
      } catch {
        window.prompt('Copiez ce lien :', url)
      }
    })
  })

  try {
    if (sessionStorage.getItem('recherche-focus') === '1') {
      sessionStorage.removeItem('recherche-focus')
      const champ = document.querySelector('form[method="get"] input[type="search"]')
      if (champ) {
        champ.focus()
        const fin = champ.value.length
        champ.setSelectionRange(fin, fin)
      }
    }
  } catch {
    // pas de restauration du focus
  }
})()
