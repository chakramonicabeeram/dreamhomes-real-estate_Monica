// Dream Homes auth scripts
(function () {
  function initProfileAvatarPreview() {
    const inputs = document.querySelectorAll('input[type="file"][data-avatar-preview]');
    inputs.forEach((input) => {
      const targetId = input.getAttribute('data-avatar-preview');
      const previewEl = targetId ? document.getElementById(targetId) : null;
      if (!previewEl) return;

      input.addEventListener('change', () => {
        const file = input.files && input.files[0];
        if (!file) return;
        const reader = new FileReader();
        reader.onload = (event) => {
          if (previewEl.tagName === 'IMG') {
            previewEl.src = event.target.result;
            previewEl.style.display = 'inline-flex';
          } else {
            previewEl.style.backgroundImage = `url(${event.target.result})`;
            previewEl.style.backgroundSize = 'cover';
            previewEl.style.backgroundPosition = 'center';
            previewEl.textContent = '';
          }
        };
        reader.readAsDataURL(file);
      });
    });
  }

  function initAuthValidation() {
    const forms = document.querySelectorAll('form[action*="/auth/"]');
    forms.forEach((form) => {
      form.addEventListener('submit', (event) => {
        const emailInput = form.querySelector('input[type="email"]');
        if (emailInput && !emailInput.value.trim()) {
          event.preventDefault();
          window.alert('Please enter a valid email address.');
          emailInput.focus();
        }
      });
    });
  }

  document.addEventListener('DOMContentLoaded', () => {
    initProfileAvatarPreview();
    initAuthValidation();
  });
})();