document
  .querySelector("input[name='instrument_id']")
  .addEventListener("change", function () {
    let instrumentID = this.value.trim();
    if (!instrumentID) return;

    fetch(CHECK_INSTRUMENT_URL + "?instrument_id=" + instrumentID)
      .then((response) => response.json())
      .then((data) => {
        if (data.exists) {
          Swal.fire({
            icon: "error",
            title: "Duplicate Instrument ID",
            text: "This Instrument ID already exists!",
          });

          this.value = "";
          this.focus();
        }
      });
  });

document.getElementById("assetForm").addEventListener("submit", function (e) {
  e.preventDefault(); // stop normal submit

  Swal.fire({
    title: "Are you sure?",
    text: "Do you want to add this Instrument?",
    icon: "question",
    showCancelButton: true,
    confirmButtonText: "Yes, Submit",
    cancelButtonText: "Cancel",
  }).then((result) => {
    if (result.isConfirmed) {
      this.submit(); // submit form
    }
  });
});
const purchaseDateInput = document.getElementById("purchase_date");
const form = document.getElementById("assetForm");

// Apply flatpickr to purchase_date
flatpickr(purchaseDateInput, {
  dateFormat: "Y-m-d",
  allowInput: true,
});
