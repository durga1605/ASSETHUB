(function () {
  "use strict";

  function syncNavItemState(collapseEl, isOpen) {
    var navItem = collapseEl.closest(".nav-item");
    if (!navItem) {
      return;
    }
    var toggle = navItem.querySelector("[data-bs-target]");
    if (isOpen) {
      navItem.classList.add("submenu");
      if (toggle) {
        toggle.setAttribute("aria-expanded", "true");
      }
    } else {
      navItem.classList.remove("submenu");
      if (toggle) {
        toggle.setAttribute("aria-expanded", "false");
      }
    }
  }

  function getCollapseInstance(collapseEl) {
    if (!window.bootstrap || !bootstrap.Collapse) {
      return null;
    }
    return bootstrap.Collapse.getOrCreateInstance(collapseEl, {
      toggle: false,
    });
  }

  function openCollapse(collapseEl) {
    if (!collapseEl || collapseEl.classList.contains("show")) {
      return;
    }
    var instance = getCollapseInstance(collapseEl);
    if (instance) {
      instance.show();
    } else {
      collapseEl.classList.add("show");
      syncNavItemState(collapseEl, true);
    }
  }

  function closeCollapse(collapseEl) {
    if (!collapseEl || !collapseEl.classList.contains("show")) {
      return;
    }
    var instance = getCollapseInstance(collapseEl);
    if (instance) {
      instance.hide();
    } else {
      collapseEl.classList.remove("show");
      syncNavItemState(collapseEl, false);
    }
  }

  function toggleCollapse(collapseEl) {
    if (!collapseEl) {
      return;
    }
    if (collapseEl.classList.contains("show")) {
      closeCollapse(collapseEl);
    } else {
      openCollapse(collapseEl);
    }
  }

  function openActiveMenu() {
    document
      .querySelectorAll(".nav-collapse .sidebar-link.active")
      .forEach(function (link) {
        openCollapse(link.closest(".collapse"));
      });
  }

  function bindCollapseSync() {
    document.querySelectorAll(".sidebar .collapse").forEach(function (el) {
      el.addEventListener("shown.bs.collapse", function () {
        syncNavItemState(el, true);
      });
      el.addEventListener("hidden.bs.collapse", function () {
        syncNavItemState(el, false);
      });
    });
  }

  function bindSidebarToggles() {
    if (typeof jQuery === "undefined") {
      return;
    }

    jQuery(".sidebar .nav-item a").off("click");

    jQuery(".sidebar .nav-item > a[data-bs-target]").on("click", function (e) {
      e.preventDefault();
      e.stopImmediatePropagation();

      var target = this.getAttribute("data-bs-target");
      if (!target) {
        return;
      }
      toggleCollapse(document.querySelector(target));
    });
  }

  function init() {
    sessionStorage.removeItem("sidebarOpenMenus");
    bindSidebarToggles();
    openActiveMenu();
    bindCollapseSync();
  }

  if (typeof jQuery !== "undefined") {
    jQuery(init);
  } else {
    document.addEventListener("DOMContentLoaded", init);
  }
})();
