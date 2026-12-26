for (const gallery of document.querySelectorAll('[data-product-gallery]')) {
  const mainLink = gallery.querySelector('[data-gallery-main]');
  const mainImage = mainLink.querySelector('img');
  let currentThumb = gallery.querySelector('[data-gallery-thumb][aria-current]');

  for (const thumb of gallery.querySelectorAll('[data-gallery-thumb]')) {
    thumb.addEventListener('click', (event) => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button !== 0) {
        return;
      }

      event.preventDefault();
      mainLink.href = thumb.href;
      mainImage.src = thumb.href;
      mainImage.alt = thumb.querySelector('img').alt;
      currentThumb.removeAttribute('aria-current');
      thumb.setAttribute('aria-current', 'true');
      currentThumb = thumb;
    });
  }
}
