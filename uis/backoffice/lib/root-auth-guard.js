(function (root) {
  "use strict";
  if (!root.TrackFlowAuth.guard()) {
    document.documentElement.innerHTML = "";
  }
})(window);
