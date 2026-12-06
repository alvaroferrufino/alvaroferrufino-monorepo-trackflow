(function (root) {
  "use strict";
  function init() {
    const button = root.document.getElementById("logout-button");
    if (!button || !root.TrackFlowAuth) return;
    button.addEventListener("click", function () {
      root.TrackFlowAuth.clearToken();
      root.location.replace("/login.html");
    });
  }
  if (root.document.readyState === "loading") {
    root.document.addEventListener("DOMContentLoaded", init, { once: true });
  } else {
    init();
  }
})(window);
