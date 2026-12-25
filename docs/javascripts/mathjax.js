// Render the TeX that pymdownx.arithmatex marks up ($...$ inline, $$...$$ display).
// See https://squidfunk.github.io/mkdocs-material/reference/math/#mathjax
window.MathJax = {
  tex: {
    inlineMath: [["\\(", "\\)"]],
    displayMath: [["\\[", "\\]"]],
    processEscapes: true,
    processEnvironments: true,
  },
  options: {
    ignoreHtmlClass: ".*|",
    // md-ellipsis: page titles in the navigation and table of contents.
    processHtmlClass: "arithmatex|md-ellipsis",
  },
};

document$.subscribe(() => {
  MathJax.startup.output.clearCache();
  MathJax.typesetClear();
  MathJax.texReset();
  MathJax.typesetPromise();
});
