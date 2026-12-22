// Dream Homes property catalog scripts
(function () {
  function initFilterAutoSubmit() {
    document.querySelectorAll('form[data-auto-filter]').forEach((form) => {
      form.querySelectorAll('select').forEach((select) => {
        select.addEventListener('change', () => form.submit());
      });
    });
  }

  function initImageFallbacks() {
    document.querySelectorAll('img[data-fallback-src]').forEach((img) => {
      img.addEventListener('error', () => {
        const fallback = img.getAttribute('data-fallback-src');
        if (fallback && img.src !== fallback) img.src = fallback;
      });
    });
  }

  function initEnquiryValidation() {
    document.querySelectorAll('form[data-enquiry-form]').forEach((form) => {
      form.addEventListener('submit', (event) => {
        const nameInput = form.querySelector('input[name="full_name"]');
        const phoneInput = form.querySelector('input[name="phone"]');
        const nameVal = ((nameInput && nameInput.value) || '').trim();
        const phoneVal = ((phoneInput && phoneInput.value) || '').trim();
        if (!nameVal || !phoneVal) {
          event.preventDefault();
          window.alert('Please enter both your name and phone number.');
        }
      });
    });
  }

  document.addEventListener('DOMContentLoaded', () => {
    initFilterAutoSubmit();
    initImageFallbacks();
    initEnquiryValidation();
  });
})();