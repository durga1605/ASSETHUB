(() => {
  const formStates = new WeakMap();

  function getConfirmation(form) {
    if (form.matches(".metallurgy-update-form")) {
      return {
        message: "Do you want to save the changes to this Metallurgy ticket?",
        confirmButtonText: "YES, UPDATE",
        confirmButtonClass: "metallurgy-confirm-update-button",
      };
    }

    if (form.matches(".delete-ticket-form")) {
      return {
        message: "Do you really want to delete this Metallurgy ticket?",
        confirmButtonText: "YES, DELETE",
        confirmButtonClass: "metallurgy-confirm-delete-button",
      };
    }

    return null;
  }

  document.addEventListener("submit", (event) => {
    const form = event.target;
    if (!(form instanceof HTMLFormElement)) return;

    const confirmation = getConfirmation(form);
    if (!confirmation) return;

    const currentState = formStates.get(form);
    if (currentState && currentState.confirmed) {
      formStates.delete(form);
      return;
    }

    event.preventDefault();
    if (currentState && currentState.pending) return;

    const submitter = event.submitter;
    formStates.set(form, { pending: true });

    window.Swal.fire({
      icon: "warning",
      title: "Are you sure?",
      text: confirmation.message,
      footer: "This action should proceed only after clicking YES.",
      showCancelButton: true,
      confirmButtonText: confirmation.confirmButtonText,
      cancelButtonText: "NO, CANCEL",
      buttonsStyling: false,
      focusCancel: true,
      background: "#ffffff",
      color: "#212529",
      customClass: {
        popup: "metallurgy-confirm-popup",
        icon: "metallurgy-confirm-icon",
        title: "metallurgy-confirm-title",
        htmlContainer: "metallurgy-confirm-message",
        footer: "metallurgy-confirm-footer",
        actions: "metallurgy-confirm-actions",
        confirmButton: confirmation.confirmButtonClass,
        cancelButton: "metallurgy-cancel-button",
      },
    }).then((result) => {
      if (!result.isConfirmed) {
        formStates.delete(form);
        return;
      }

      if (!form.reportValidity()) {
        formStates.delete(form);
        return;
      }

      formStates.set(form, { confirmed: true });
      if (submitter && submitter.form === form) {
        form.requestSubmit(submitter);
      } else {
        form.requestSubmit();
      }
    });
  });
})();
