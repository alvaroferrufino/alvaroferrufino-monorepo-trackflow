(function (root) {
  "use strict";
  function protectInventoryPage() {
    return root.TrackFlowAuth.guard();
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { protectInventoryPage };
  root.protectInventoryPage = protectInventoryPage;
})(typeof window !== "undefined" ? window : globalThis);
