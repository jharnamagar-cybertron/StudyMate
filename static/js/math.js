/*
  static/js/math.js
  Draws LaTeX maths (e.g. $x^2$, $$x^2 - 4 = 0$$) as real maths notation using KaTeX.
  Only looks inside elements with class "math-content" (AI answers, quiz questions).
  throwOnError: false -> if the AI wrote invalid maths, it is shown as red text
  instead of breaking the page.
*/
document.addEventListener("DOMContentLoaded", function () {
    if (typeof renderMathInElement !== "function") {
        return; // KaTeX didn't load (e.g. no internet): the maths stays as plain text
    }
    document.querySelectorAll(".math-content").forEach(function (element) {
        renderMathInElement(element, {
            delimiters: [
                { left: "$$", right: "$$", display: true },
                { left: "\\[", right: "\\]", display: true },
                { left: "\\(", right: "\\)", display: false },
                { left: "$", right: "$", display: false }
            ],
            throwOnError: false
        });
    });
});