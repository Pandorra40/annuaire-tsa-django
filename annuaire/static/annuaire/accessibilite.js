(function () {
  var html = document.documentElement
  var tailles = ['text-sm', 'text-md', 'text-lg', 'text-xl']

  function lire(cle, defaut) {
    try {
      return localStorage.getItem(cle) ?? defaut
    } catch (e) {
      return defaut
    }
  }

  var idx = Number(lire('tailleIdx', '1'))
  if (!Number.isInteger(idx) || idx < 0 || idx > 3) idx = 1
  tailles.forEach(function (taille) {
    html.classList.remove(taille)
  })
  html.classList.add(tailles[idx])
  if (lire('lecture', '0') === '1') html.classList.add('lecture')
  if (lire('contraste', '0') === '1') html.classList.add('contraste')
  if (lire('falc', '0') === '1') html.classList.add('falc')
})()
