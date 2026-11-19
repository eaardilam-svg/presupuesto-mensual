/*
 * Ayudas visuales para los formularios.
 * Importante: la validación real se hace SIEMPRE en el servidor (app/validaciones.py);
 * este script solo mejora la experiencia de quien usa la página.
 */
(function () {
  "use strict";

  // Mostrar / ocultar contraseña
  document.querySelectorAll("[data-alternar-password]").forEach(function (boton) {
    boton.addEventListener("click", function () {
      var campo = document.getElementById(boton.getAttribute("data-alternar-password"));
      if (!campo) { return; }
      var estabaVisible = campo.type === "text";
      campo.type = estabaVisible ? "password" : "text";
      boton.textContent = estabaVisible ? "Mostrar" : "Ocultar";
      boton.setAttribute("aria-pressed", String(!estabaVisible));
    });
  });

  // Requisitos de contraseña en tiempo real (solo en el formulario de registro)
  var password = document.getElementById("password");
  var confirmacion = document.getElementById("confirmacion");
  var lista = document.getElementById("requisitos");
  var ayudaCoincidencia = document.getElementById("ayuda-coincidencia");
  if (!password || !lista) { return; }

  function marcar(regla, cumple) {
    var item = lista.querySelector('[data-regla="' + regla + '"]');
    if (item) { item.classList.toggle("cumple", cumple); }
  }

  function actualizar() {
    var valor = password.value;
    marcar("longitud", valor.length >= 8);
    marcar("letra", /\p{L}/u.test(valor));
    marcar("numero", /\p{Nd}/u.test(valor));
    if (ayudaCoincidencia && confirmacion) {
      ayudaCoincidencia.hidden = !(valor.length > 0 && valor === confirmacion.value);
    }
  }

  password.addEventListener("input", actualizar);
  if (confirmacion) { confirmacion.addEventListener("input", actualizar); }
  actualizar();
})();
