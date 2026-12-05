(function () {
  "use strict";
  const form = document.getElementById("login-form");
  const message = document.getElementById("login-message");
  const button = document.getElementById("submit-button");
  const apiOrigin = window.TrackFlowApiConfig.resolveApiOrigin();
  const next = window.TrackFlowAuth.safeNext(new URLSearchParams(window.location.search).get("next"));
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    message.hidden = true;
    button.disabled = true;
    button.textContent = "Verificando…";
    const formData = new FormData(form);
    try {
      const response = await fetch(`${apiOrigin}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: formData.get("email"), password: formData.get("password") }),
      });
      let data = null;
      try { data = await response.json(); } catch { /* Hide unexpected server response */ }
      if (!response.ok || typeof data?.access_token !== "string") {
        throw new Error(response.status === 401 ? "Correo o contraseña incorrectos." : "No se pudo iniciar sesión. Comprueba los datos e inténtalo de nuevo.");
      }
      window.localStorage.setItem(window.TrackFlowAuth.TOKEN_KEY, data.access_token);
      window.location.replace(next);
    } catch (error) {
      message.textContent = error instanceof TypeError
        ? `No se puede conectar con la API. Comprueba que esté disponible en ${apiOrigin}.`
        : error.message;
      message.hidden = false;
    } finally {
      button.disabled = false;
      button.textContent = "Iniciar sesión";
    }
  });
})();
