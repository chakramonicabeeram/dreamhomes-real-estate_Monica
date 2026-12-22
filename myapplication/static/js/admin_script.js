// Dream Homes admin scripts
(function () {
  function initAvatarPreviews() {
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

  function initStatusConfirmations() {
    const forms = document.querySelectorAll('form[data-confirm-status]');
    forms.forEach((form) => {
      form.addEventListener('submit', (event) => {
        const status = (form.getAttribute('data-confirm-status') || '').toLowerCase();
        const userName = form.getAttribute('data-user-name') || 'this user';
        if (status === 'rejected' || status === 'hold') {
          const ok = window.confirm(`Set ${userName}'s status to "${status}"?`);
          if (!ok) event.preventDefault();
        }
      });
    });
  }

  document.addEventListener('DOMContentLoaded', () => {
    initAvatarPreviews();
    initStatusConfirmations();
  });
})();