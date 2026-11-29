// markdown-it 15.0.3 is served locally with the site. Raw HTML stays disabled.
const markdown = window.markdownit({ html: false });
for (const cell of document.querySelectorAll('.notebook-markdown')) {
  cell.innerHTML = markdown.render(cell.textContent);
  cell.classList.add('rendered');
}
window.Prism.highlightAllUnder(document.querySelector('.notebook'));
