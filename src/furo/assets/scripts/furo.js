import Gumshoe from "./gumshoe-patched.js";

////////////////////////////////////////////////////////////////////////////////
// Scroll Handling
////////////////////////////////////////////////////////////////////////////////
var tocScroll = null;
var header = null;
var lastScrollTop = document.documentElement.scrollTop;
const GO_TO_TOP_OFFSET = 64;

function scrollHandlerForHeader(positionY) {
  if (positionY > 0) {
    header.classList.add("scrolled");
  } else {
    header.classList.remove("scrolled");
  }
}

function scrollHandlerForBackToTop(positionY) {
  if (positionY < GO_TO_TOP_OFFSET) {
    document.documentElement.classList.remove("show-back-to-top");
  } else {
    if (positionY < lastScrollTop) {
      document.documentElement.classList.add("show-back-to-top");
    } else if (positionY > lastScrollTop) {
      document.documentElement.classList.remove("show-back-to-top");
    }
  }
  lastScrollTop = positionY;
}

function scrollHandlerForTOC(positionY) {
  if (tocScroll === null) {
    return;
  }

  // top of page.
  if (positionY == 0) {
    tocScroll.scrollTo(0, 0);
  } else if (
    // bottom of page.
    Math.ceil(positionY) >=
    Math.floor(document.documentElement.scrollHeight - window.innerHeight)
  ) {
    tocScroll.scrollTo(0, tocScroll.scrollHeight);
  } else {
    // somewhere in the middle.
    const current = document.querySelector(".scroll-current");
    if (current == null) {
      return;
    }

    // https://github.com/pypa/pip/issues/9159 This breaks scroll behaviours.
    // // scroll the currently "active" heading in toc, into view.
    // const rect = current.getBoundingClientRect();
    // if (0 > rect.top) {
    //   current.scrollIntoView(true); // the argument is "alignTop"
    // } else if (rect.bottom > window.innerHeight) {
    //   current.scrollIntoView(false);
    // }
  }
}

function scrollHandler(positionY) {
  scrollHandlerForHeader(positionY);
  scrollHandlerForBackToTop(positionY);
  scrollHandlerForTOC(positionY);
}

////////////////////////////////////////////////////////////////////////////////
// Theme Toggle
////////////////////////////////////////////////////////////////////////////////
function setTheme(mode) {
  if (mode !== "light" && mode !== "dark" && mode !== "auto") {
    console.error(`Got invalid theme mode: ${mode}. Resetting to auto.`);
    mode = "auto";
  }

  document.body.dataset.theme = mode;
  localStorage.setItem("theme", mode);
  console.log(`Changed to ${mode} mode.`);
}

function cycleThemeOnce() {
  const currentTheme = localStorage.getItem("theme") || "auto";
  const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;

  if (prefersDark) {
    // Auto (dark) -> Light -> Dark
    if (currentTheme === "auto") {
      setTheme("light");
    } else if (currentTheme == "light") {
      setTheme("dark");
    } else {
      setTheme("auto");
    }
  } else {
    // Auto (light) -> Dark -> Light
    if (currentTheme === "auto") {
      setTheme("dark");
    } else if (currentTheme == "dark") {
      setTheme("light");
    } else {
      setTheme("auto");
    }
  }
}

////////////////////////////////////////////////////////////////////////////////
// Read the Docs addons
////////////////////////////////////////////////////////////////////////////////
// Add CSS to the shadow roots of an addon's elements, existing and future
// (e.g. `<readthedocs-search>` is only created once the addon data arrives).
function restyleReadTheDocs(name, css) {
  const sheet = new CSSStyleSheet();
  sheet.replaceSync(css);
  const adopt = (root) => {
    root.adoptedStyleSheets = [...root.adoptedStyleSheets, sheet];
  };
  customElements.whenDefined(name).then((cls) => {
    for (const { shadowRoot } of document.querySelectorAll(name)) {
      if (shadowRoot) adopt(shadowRoot);
    }
    const { createRenderRoot } = cls.prototype;
    cls.prototype.createRenderRoot = function () {
      const root = createRenderRoot.call(this);
      adopt(root);
      return root;
    };
  });
}

function setupReadTheDocs() {
  // The RTD logos are <img>s of single-colour SVGs (light in the flyout, dark in the search),
  // so they vanish on one of our backgrounds: filter both to a mid grey that works on either.
  // flyout.css hardcodes things no custom property can override, e.g. `.container { position: fixed }`.
  restyleReadTheDocs(
    "readthedocs-flyout",
    `
    .container { position: static; max-width: none; max-height: none; }
    header > span svg.icon { color: var(--readthedocs-flyout-color); }
    header > img.logo { filter: brightness(0.5); }
    `,
  );
  restyleReadTheDocs(
    "readthedocs-search",
    `.credits img { filter: invert(1) brightness(0.6); }`,
  );

  // https://docs.readthedocs.com/platform/stable/addons.html#integrate-with-search-as-you-type
  document.addEventListener("readthedocs-addons-data-ready", (event) => {
    const { addons } = event.detail.data();
    // Each addon can be disabled in the project's RTD settings.
    if (addons.flyout?.enabled) {
      document.documentElement.classList.add("readthedocs-flyout-enabled");
    }
    if (!addons.search?.enabled) return;
    // Delegated: this event can fire before the sidebar exists.
    document.addEventListener("focusin", ({ target }) => {
      if (!target.matches("input.sidebar-search")) return;
      target.blur();
      document.dispatchEvent(new CustomEvent("readthedocs-search-show"));
    });
  });
}

////////////////////////////////////////////////////////////////////////////////
// Setup
////////////////////////////////////////////////////////////////////////////////
function setupScrollHandler() {
  // Taken from https://developer.mozilla.org/en-US/docs/Web/API/Document/scroll_event
  let last_known_scroll_position = 0;
  let ticking = false;

  window.addEventListener("scroll", function (e) {
    last_known_scroll_position = window.scrollY;

    if (!ticking) {
      window.requestAnimationFrame(function () {
        scrollHandler(last_known_scroll_position);
        ticking = false;
      });

      ticking = true;
    }
  });
  window.scroll();
}

function setupScrollSpy() {
  if (tocScroll === null) {
    return;
  }

  // Scrollspy -- highlight table on contents, based on scroll
  new Gumshoe(".toc-tree a", {
    reflow: true,
    recursive: true,
    navClass: "scroll-current",
    offset: () => {
      let rem = parseFloat(getComputedStyle(document.documentElement).fontSize);
      const headerRect = header.getBoundingClientRect();
      return headerRect.top + headerRect.height + 2.5 * rem + 1;
    },
  });
}

function setupTheme() {
  // Attach event handlers for toggling themes
  const buttons = document.getElementsByClassName("theme-toggle");
  Array.from(buttons).forEach((btn) => {
    btn.addEventListener("click", cycleThemeOnce);
  });
}

function setup() {
  setupTheme();
  setupScrollHandler();
  setupScrollSpy();
}

////////////////////////////////////////////////////////////////////////////////
// Main entrypoint
////////////////////////////////////////////////////////////////////////////////
function main() {
  document.body.parentNode.classList.remove("no-js");

  header = document.querySelector("header");
  tocScroll = document.querySelector(".toc-scroll");

  setup();
}

// Outside of `main`: the addons can fire their data event before DOMContentLoaded.
setupReadTheDocs();
document.addEventListener("DOMContentLoaded", main);
